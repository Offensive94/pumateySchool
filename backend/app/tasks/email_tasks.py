"""
Email sending tasks.
"""

from celery import shared_task
from app.core.config import settings
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
import logging

logger = logging.getLogger(__name__)


@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def send_email(
    self,
    to_email: str,
    subject: str,
    html_content: str,
    text_content: str | None = None,
    attachments: list[dict] | None = None,
) -> bool:
    """Send email via SMTP."""
    if not settings.SMTP_HOST or not settings.SMTP_USER:
        logger.warning("SMTP not configured, skipping email")
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"{settings.EMAIL_FROM_NAME} <{settings.EMAIL_FROM}>"
        msg["To"] = to_email

        # Add text part
        if text_content:
            msg.attach(MIMEText(text_content, "plain"))

        # Add HTML part
        msg.attach(MIMEText(html_content, "html"))

        # Add attachments
        if attachments:
            for att in attachments:
                part = MIMEBase("application", "octet-stream")
                part.set_payload(att["content"])
                encoders.encode_base64(part)
                part.add_header(
                    "Content-Disposition",
                    f'attachment; filename="{att["filename"]}"',
                )
                msg.attach(part)

        # Send
        with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
            if settings.SMTP_USE_TLS:
                server.starttls()
            server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
            server.send_message(msg)

        logger.info(f"Email sent to {to_email}: {subject}")
        return True

    except Exception as exc:
        logger.error(f"Failed to send email to {to_email}: {exc}")
        raise self.retry(exc=exc)


@shared_task
def send_password_reset_email(email: str, reset_link: str, user_name: str) -> bool:
    """Send password reset email."""
    subject = "Сброс пароля - Pumatey School"
    html = f"""
    <html>
    <body>
        <h2>Сброс пароля</h2>
        <p>Здравствуйте, {user_name}!</p>
        <p>Вы запросили сброс пароля для вашей учетной записи.</p>
        <p><a href="{reset_link}" style="background: #0ea5e9; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">Сбросить пароль</a></p>
        <p>Ссылка действительна 1 час.</p>
        <p>Если вы не запрашивали сброс, проигнорируйте это письмо.</p>
        <hr>
        <p style="color: #64748b; font-size: 12px;">Pumatey School</p>
    </body>
    </html>
    """
    text = f"Сброс пароля для {reset_link}"
    return send_email.delay(email, subject, html, text)


@shared_task
def send_welcome_email(email: str, user_name: str, temp_password: str) -> bool:
    """Send welcome email with credentials."""
    subject = "Добро пожаловать в Pumatey School"
    html = f"""
    <html>
    <body>
        <h2>Добро пожаловать в Pumatey School!</h2>
        <p>Здравствуйте, {user_name}!</p>
        <p>Для вас создана учетная запись в системе Pumatey School.</p>
        <p><strong>Временный пароль:</strong> {temp_password}</p>
        <p>Пожалуйста, войдите в систему и смените пароль при первом входе.</p>
        <p><a href="{settings.FRONTEND_URL}/login" style="background: #0ea5e9; color: white; padding: 12px 24px; text-decoration: none; border-radius: 6px; display: inline-block;">Войти в систему</a></p>
        <hr>
        <p style="color: #64748b; font-size: 12px;">Pumatey School</p>
    </body>
    </html>
    """
    text = f"Добро пожаловать! Ваш временный пароль: {temp_password}"
    return send_email.delay(email, subject, html, text)