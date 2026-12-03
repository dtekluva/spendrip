import logging

import requests
from django.conf import settings
from django.core.mail.backends.base import BaseEmailBackend

log = logging.getLogger(__name__)

API_URL = "https://api.resend.com/emails"


class ResendBackend(BaseEmailBackend):
    """Django email backend that sends through Resend's HTTP API (POST /emails). The key can only send from mg.spendrip.com."""

    def send_messages(self, email_messages):
        sent = 0
        for msg in email_messages or []:
            body = {"from": msg.from_email, "to": list(msg.to), "subject": msg.subject, "text": msg.body}
            if msg.cc:
                body["cc"] = list(msg.cc)
            if msg.bcc:
                body["bcc"] = list(msg.bcc)
            if msg.reply_to:
                body["reply_to"] = list(msg.reply_to)
            for content, mimetype in getattr(msg, "alternatives", []) or []:
                if mimetype == "text/html":
                    body["html"] = content
            try:
                r = requests.post(API_URL, json=body, timeout=15,
                                  headers={"Authorization": f"Bearer {settings.RESEND_API_KEY}"})
                r.raise_for_status()
                sent += 1
            except requests.RequestException as e:
                detail = getattr(getattr(e, "response", None), "text", "")[:300]
                log.warning("resend send to %s failed: %s %s", msg.to, e, detail)
                if not self.fail_silently:
                    raise
        return sent
