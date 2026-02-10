"""Azure AI Foundry LLM client factory.

All LLM calls go through Azure AI Foundry — NO direct OpenAI calls.
"""

from functools import lru_cache

from langchain_openai import AzureChatOpenAI, AzureOpenAIEmbeddings

from config.logging_config import get_logger
from config.settings import get_settings

logger = get_logger("llm")


@lru_cache
def get_llm(model: str = "gpt-5.2", temperature: float = 0.1) -> AzureChatOpenAI:
    """Get Azure AI Foundry chat model instance.

    Args:
        model: Model deployment name (default: gpt-5.2).
        temperature: Sampling temperature (default: 0.1 for deterministic output).

    Returns:
        AzureChatOpenAI instance configured for Azure AI Foundry.
    """
    settings = get_settings()
    logger.info("Initializing Azure AI Foundry LLM: %s", model)

    return AzureChatOpenAI(
        azure_deployment=model,
        azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
        api_key=settings.AZURE_OPENAI_API_KEY,
        api_version=settings.AZURE_OPENAI_API_VERSION,
        temperature=temperature,
        max_tokens=4096,
    )


@lru_cache
def get_mini_llm(temperature: float = 0.0) -> AzureChatOpenAI:
    """Get fast/cheap model for simple classification tasks."""
    return get_llm(model="gpt-5-mini", temperature=temperature)


@lru_cache
def get_embedding_model() -> AzureOpenAIEmbeddings:
    """Get Azure AI Foundry embedding model (1536 dimensions).

    Used for signal deduplication via pgvector cosine similarity.
    """
    settings = get_settings()
    logger.info("Initializing Azure AI Foundry embedding model.")

    return AzureOpenAIEmbeddings(
        azure_deployment="text-embedding-3-large",
        azure_endpoint=settings.AZURE_OPENAI_ENDPOINT,
        api_key=settings.AZURE_OPENAI_API_KEY,
        api_version=settings.AZURE_OPENAI_API_VERSION,
    )
