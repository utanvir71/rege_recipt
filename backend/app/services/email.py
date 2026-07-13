import logging
import smtplib
from email.message import EmailMessage

from app.core.config import Settings


logger = logging.getLogger(__name__)


def send_password_reset_email(
    recipient: str,
    reset_url: str,
    settings: Settings,
) -> None:
    if not settings.smtp_host or not settings.smtp_from_email:
        logger.warning("Password reset link fallback: %s", reset_url)
        return

    message = EmailMessage()
    message["Subject"] = "Reset your RageReceipt password"
    message["From"] = settings.smtp_from_email
    message["To"] = recipient
    message.set_content(
        "Use this link to reset your RageReceipt password. "
        f"It expires in {settings.password_reset_token_expire_minutes} minutes.\n\n"
        f"{reset_url}"
    )

    try:
        with smtplib.SMTP(
            settings.smtp_host,
            settings.smtp_port,
            timeout=settings.smtp_timeout_seconds,
        ) as smtp:
            if settings.smtp_use_tls:
                smtp.starttls()
            if settings.smtp_username:
                password = (
                    settings.smtp_password.get_secret_value()
                    if settings.smtp_password is not None
                    else ""
                )
                smtp.login(settings.smtp_username, password)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException):
        logger.exception("Password reset email delivery failed")
