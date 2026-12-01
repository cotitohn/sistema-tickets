import logging
import re
import smtplib
from email.message import EmailMessage

from app.core.config import get_settings

logger = logging.getLogger(__name__)

_HEADER_CONTROLS = re.compile(r"[\x00-\x1f\x7f\u0085\u2028\u2029]+")


def sanitize_header(value: str) -> str:
    return _HEADER_CONTROLS.sub(" ", value).strip()


def deliver(recipients: list[str], subject: str, body: str) -> bool:
    settings = get_settings()
    if not settings.smtp_host or not settings.smtp_from or not recipients:
        return False
    message = EmailMessage()
    message["Subject"] = sanitize_header(subject)
    message["From"] = sanitize_header(settings.smtp_from)
    message["To"] = sanitize_header(", ".join(recipients))
    message.set_content(body)
    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            if settings.smtp_tls:
                smtp.starttls()
            if settings.smtp_user:
                smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
    except (OSError, smtplib.SMTPException):
        logger.exception("No se pudo enviar el correo de aprobación")
        return False
    return True
