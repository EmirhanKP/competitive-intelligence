"""Blob service — Azure Blob Storage for reports and artifacts."""

from config.azure_clients import get_blob_service_client
from config.logging_config import get_logger
from config.settings import get_settings

logger = get_logger("blob")


async def upload_report(content: str, filename: str) -> str | None:
    """Upload report content to Azure Blob Storage. Returns URL or None."""
    client = get_blob_service_client()
    settings = get_settings()

    if client is None:
        logger.warning("Blob client not configured — skipping upload.")
        return None

    try:
        container_client = client.get_container_client(settings.AZURE_BLOB_CONTAINER_REPORTS)
        blob_client = container_client.get_blob_client(filename)
        blob_client.upload_blob(content.encode("utf-8"), overwrite=True)

        url = blob_client.url
        logger.info("Report uploaded: %s", url)
        return url

    except Exception as e:
        logger.error("Failed to upload report '%s': %s", filename, e)
        return None


async def get_report(blob_url: str) -> bytes | None:
    """Download report from Azure Blob Storage."""
    client = get_blob_service_client()

    if client is None:
        logger.warning("Blob client not configured.")
        return None

    try:
        blob_client = client.get_blob_client_from_url(blob_url)
        downloader = blob_client.download_blob()
        return downloader.readall()

    except Exception as e:
        logger.error("Failed to download report '%s': %s", blob_url, e)
        return None
