"""Sends one email through Brevo's web API. Plain SMTP is blocked on free hosting, HTTPS is not."""
import json
import urllib.request

from .config import get_settings

URL = "https://api.brevo.com/v3/smtp/email"


def enabled() -> bool:
    s = get_settings()
    return bool(s.brevo_api_key and s.alert_from_email)


def send(to: list[str], subject: str, text: str, html: str) -> None:
    """Raises if Brevo does not accept the message. One message each, so people do not see each other's address."""
    s = get_settings()
    body = {"sender": {"name": "WareMind", "email": s.alert_from_email}, "subject": subject, "textContent": text, "htmlContent": html,
            "messageVersions": [{"to": [{"email": address}]} for address in to]}
    request = urllib.request.Request(URL, json.dumps(body).encode(), {
        "api-key": s.brevo_api_key, "content-type": "application/json", "accept": "application/json"})
    with urllib.request.urlopen(request, timeout=10):
        pass
