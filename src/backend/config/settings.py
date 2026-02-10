"""Application settings — loaded from environment variables / .env / Azure Key Vault."""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # Database
    DATABASE_URL: str = "postgresql+asyncpg://cimas:cimas_dev@localhost:5432/cimas_dev"

    # Azure Key Vault (production — leave empty for local dev)
    AZURE_KEY_VAULT_URL: str = ""

    # Azure AI Foundry (LLM + Embeddings)
    AZURE_OPENAI_ENDPOINT: str = ""
    AZURE_OPENAI_API_KEY: str = ""
    AZURE_OPENAI_DEPLOYMENT_GPT: str = "gpt-5.2"
    AZURE_OPENAI_DEPLOYMENT_MINI: str = "gpt-5-mini"
    AZURE_OPENAI_DEPLOYMENT_EMBEDDING: str = "text-embedding-3-large"

    # Brave Search
    BRAVE_API_KEY: str = ""

    # Azure Blob Storage
    AZURE_BLOB_CONNECTION_STRING: str = ""
    AZURE_BLOB_CONTAINER_REPORTS: str = "reports"

    # Azure Communication Services
    AZURE_COMM_SERVICES_CONNECTION_STRING: str = ""
    AZURE_EMAIL_SENDER: str = "DoNotReply@cimas.thyssenkrupp.com"

    # Entra ID
    ENTRA_TENANT_ID: str = ""
    ENTRA_CLIENT_ID: str = ""
    ENTRA_AUDIENCE: str = "api://cimas-backend"

    # Application
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "DEBUG"
    CORS_ORIGINS: str = "http://localhost:3000"

    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins from comma-separated string."""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        """Check if running in production."""
        return self.ENVIRONMENT == "production"


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
