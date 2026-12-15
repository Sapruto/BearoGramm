import asyncio
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import aiosmtplib

from src.core.logger import get_logger
from src.core.settings import Settings

from .client_interface import ClientInterface

logger = get_logger(__name__)


class ClientSMTP(ClientInterface):
    def __init__(self, max_retries: int = 3, retry_delay: int = 1):
        self.smtp_host = Settings.EMAIL.SMTP.HOST
        self.smtp_port = Settings.EMAIL.SMTP.PORT
        self.smtp_user = Settings.EMAIL.SMTP.USER
        self.smtp_password = Settings.EMAIL.SMTP.PASSWORD
        self.smtp_timeout = Settings.EMAIL.SMTP.TIMEOUT
        self.sender_email = Settings.EMAIL.SMTP.MAIL_DEFAULT_SENDER

        self.max_retries = max_retries
        self.retry_delay = retry_delay

    async def _send_with_retry(self, msg: MIMEMultipart) -> bool:
        last_error = None
        for attempt in range(1, self.max_retries + 1):
            try:
                async with aiosmtplib.SMTP(
                    hostname=self.smtp_host,
                    port=self.smtp_port,
                    use_tls=(self.smtp_port == 465),
                    timeout=self.smtp_timeout,
                ) as server:
                    await server.login(self.smtp_user, self.smtp_password)
                    await server.send_message(msg)
                return True
            except Exception as e:
                logger.warning(f"Attempt {attempt} failed: {e}")
                last_error = e
            if attempt < self.max_retries:
                await asyncio.sleep(self.retry_delay * attempt)

        logger.error(f"Error sending email to {msg['To']} after {self.max_retries} retries: {last_error}", exc_info=True)
        return False

    def _build_message(self, to_email: str, subject: str, code: str, ttl_minutes: int) -> MIMEMultipart:
        text = f"Your Code: {code}\nCode is working {ttl_minutes} minutes."
        html = f"<p>Your Code: <b>{code}</b></p><p>Code is working {ttl_minutes} minutes.</p>"

        msg = MIMEMultipart("alternative")
        msg["Subject"] = subject
        msg["From"] = f"AdBear <{self.sender_email or self.smtp_user}>"
        msg["To"] = to_email
        msg.attach(MIMEText(text, "plain", "utf-8"))
        msg.attach(MIMEText(html, "html", "utf-8"))
        return msg

    async def _send_code(self, to_email: str, subject: str, code: str, ttl_minutes: int) -> bool:
        msg = self._build_message(to_email, subject, code, ttl_minutes)
        return await self._send_with_retry(msg)

    async def send_login(self, email: str, code: str, time_of_live_per_minutes: int) -> bool:
        return await self._send_code(email, "Code to enter - AdBear", code, time_of_live_per_minutes)

    async def send_verify(self, email: str, code: str, time_of_live_per_minutes: int) -> bool:
        return await self._send_code(email, "Verify email - AdBear", code, time_of_live_per_minutes)


def get_client_smtp() -> ClientSMTP:
    return ClientSMTP()
