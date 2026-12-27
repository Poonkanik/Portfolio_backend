import html

import httpx

from app.config import Settings

RESEND_URL = "https://api.resend.com/emails"


class EmailConfigurationError(RuntimeError):
    """Raised when required email environment variables are missing."""


class EmailDeliveryError(RuntimeError):
    """Raised when Resend fails to deliver the email."""


async def send_contact_email(
    settings: Settings,
    name: str,
    email: str,
    message: str,
) -> dict:
    """Send a contact form notification via the Resend REST API."""
    if not (settings.resend_api_key and settings.email_to and settings.email_from):
        raise EmailConfigurationError(
            "Email service is not configured. Set RESEND_API_KEY, EMAIL_TO, and EMAIL_FROM."
        )

    safe_name = html.escape(name)
    safe_email = html.escape(email)
    safe_message = html.escape(message).replace("\n", "<br/>")

    payload = {
        "from": settings.email_from,
        "to": [settings.email_to],
        "reply_to": email,
        "subject": f"New Contact Form Message from {name}",
        "html": (
            "<div style='font-family:Inter,Arial,sans-serif;line-height:1.6;color:#0f172a'>"
            "<h2 style='margin:0 0 12px'>New Portfolio Contact Message</h2>"
            f"<p><strong>Name:</strong> {safe_name}</p>"
            f"<p><strong>Email:</strong> {safe_email}</p>"
            f"<p><strong>Message:</strong><br/>{safe_message}</p>"
            "</div>"
        ),
    }

    headers = {
        "Authorization": f"Bearer {settings.resend_api_key}",
        "Content-Type": "application/json",
    }

    async with httpx.AsyncClient(timeout=15.0) as client:
        response = await client.post(RESEND_URL, json=payload, headers=headers)

    if response.status_code >= 400:
        raise EmailDeliveryError(
            f"Resend API returned {response.status_code}: {response.text}"
        )

    return response.json() if response.content else {"status": "sent"}
