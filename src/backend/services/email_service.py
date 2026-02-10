"""Email service — sends emails via Azure Communication Services."""

from config.azure_clients import get_email_client
from config.logging_config import get_logger
from config.settings import get_settings

logger = get_logger("email")


async def send_email(
    recipients: list[str],
    subject: str,
    html_body: str,
) -> bool:
    """
    Send an email via Azure Communication Services.
    Returns True if sent successfully, False otherwise.
    """
    client = get_email_client()
    settings = get_settings()

    if client is None:
        logger.warning("Email client not configured — skipping email send.")
        return False

    if not recipients:
        logger.warning("No recipients specified — skipping email send.")
        return False

    try:
        message = {
            "senderAddress": settings.AZURE_EMAIL_SENDER,
            "recipients": {
                "to": [{"address": r} for r in recipients],
            },
            "content": {
                "subject": subject,
                "html": html_body,
            },
        }

        poller = client.begin_send(message)
        result = poller.result()
        logger.info("Email sent successfully to %d recipients: %s", len(recipients), subject)
        return True

    except Exception as e:
        logger.error("Failed to send email '%s': %s", subject, e)
        return False
