"""Lazy-init factory for Azure SDK clients."""

from functools import lru_cache

from config.settings import get_settings


@lru_cache
def get_blob_service_client():
    """Get Azure Blob Storage client."""
    from azure.storage.blob import BlobServiceClient

    settings = get_settings()
    if not settings.AZURE_BLOB_CONNECTION_STRING:
        return None
    return BlobServiceClient.from_connection_string(settings.AZURE_BLOB_CONNECTION_STRING)


@lru_cache
def get_email_client():
    """Get Azure Communication Services email client."""
    from azure.communication.email import EmailClient

    settings = get_settings()
    if not settings.AZURE_COMM_SERVICES_CONNECTION_STRING:
        return None
    return EmailClient.from_connection_string(settings.AZURE_COMM_SERVICES_CONNECTION_STRING)


@lru_cache
def get_keyvault_client():
    """Get Azure Key Vault secret client."""
    from azure.identity import DefaultAzureCredential
    from azure.keyvault.secrets import SecretClient

    settings = get_settings()
    if not settings.AZURE_KEY_VAULT_URL:
        return None
    credential = DefaultAzureCredential()
    return SecretClient(vault_url=settings.AZURE_KEY_VAULT_URL, credential=credential)
