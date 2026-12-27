import asyncio
from email.message import EmailMessage
import html
import smtplib
import ssl

from app.config import Settings


class EmailConfigurationError(RuntimeError):
    """Raised when required SMTP environment variables are missing."""


class EmailDeliveryError(RuntimeError):
    """Raised when SMTP fails to deliver the email."""


def _send_smtp_sync(
    host: str,
    port: int,
    user: str,
    password: str,
    sender: str,
    recipient: str,
    reply_to: str,
    name: str,
    email: str,
    message: str,
) -> None:
    safe_name = html.escape(name)
    safe_email = html.escape(email)
    safe_message = html.escape(message).replace("\n", "<br/>")

    msg = EmailMessage()
    msg["Subject"] = f"New Contact Form Message from {name}"
    msg["From"] = sender
    msg["To"] = recipient
    msg["Reply-To"] = reply_to

    msg.set_content(
        f"New Portfolio Contact Message\n\n"
        f"Name: {name}\n"
        f"Email: {email}\n\n"
        f"Message:\n{message}\n"
    )
    msg.add_alternative(
        (
            "<div style='font-family:Inter,Arial,sans-serif;line-height:1.6;color:#0f172a'>"
            "<h2 style='margin:0 0 12px'>New Portfolio Contact Message</h2>"
            f"<p><strong>Name:</strong> {safe_name}</p>"
            f"<p><strong>Email:</strong> {safe_email}</p>"
            f"<p><strong>Message:</strong><br/>{safe_message}</p>"
            "</div>"
        ),
        subtype="html",
    )

    context = ssl.create_default_context()
    try:
        if port == 465:
            with smtplib.SMTP_SSL(host, port, timeout=15, context=context) as server:
                server.login(user, password)
                server.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=15) as server:
                server.ehlo()
                server.starttls(context=context)
                server.ehlo()
                server.login(user, password)
                server.send_message(msg)
    except (smtplib.SMTPException, OSError) as exc:
        raise EmailDeliveryError(f"SMTP delivery failed: {exc}") from exc


async def send_contact_email(
    settings: Settings,
    name: str,
    email: str,
    message: str,
) -> dict:
    """Send a contact form notification via SMTP (Gmail)."""
    missing = [
        var_name
        for var_name, value in (
            ("SMTP_USER", settings.smtp_user),
            ("SMTP_PASSWORD", settings.smtp_password),
        )
        if not value or not value.strip()
    ]
    if missing:
        raise EmailConfigurationError(
            f"Email service is missing required environment variables: {', '.join(missing)}"
        )

    smtp_user = settings.smtp_user.strip()
    smtp_password = settings.smtp_password.replace(" ", "").strip()
    recipient = settings.email_to.strip() or smtp_user
    sender = settings.email_from.strip() or f"Portfolio Contact <{smtp_user}>"

    await asyncio.to_thread(
        _send_smtp_sync,
        settings.smtp_host,
        settings.smtp_port,
        smtp_user,
        smtp_password,
        sender,
        recipient,
        email,
        name,
        email,
        message,
    )

    return {"status": "sent"}
