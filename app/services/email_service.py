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
    """Send a contact form notification via the Resend HTTPS API (port 443)."""
    missing = [
        var_name
        for var_name, value in (
            ("RESEND_API_KEY", settings.resend_api_key),
            ("EMAIL_TO", settings.email_to),
            ("EMAIL_FROM", settings.email_from),
        )
        if not value or not value.strip()
    ]
    if missing:
        raise EmailConfigurationError(
            f"Email service is missing required environment variables: {', '.join(missing)}"
        )

    safe_name = html.escape(name)
    safe_email = html.escape(email)
    safe_message = html.escape(message).replace("\n", "<br/>")

    payload = {
        "from": settings.email_from.strip(),
        "to": [settings.email_to.strip()],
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
        "Authorization": f"Bearer {settings.resend_api_key.strip()}",
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            response = await client.post(RESEND_URL, json=payload, headers=headers)
    except httpx.HTTPError as exc:
        raise EmailDeliveryError(f"Resend request error: {exc}") from exc

    if response.status_code >= 400:
        raise EmailDeliveryError(
            f"Resend API returned {response.status_code}: {response.text}"
        )

    return response.json() if response.content else {"status": "sent"}
