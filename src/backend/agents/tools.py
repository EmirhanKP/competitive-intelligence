"""LangChain tools for agent use — Brave Search + embedding."""

from langchain_core.tools import tool

from agents.llm import get_embedding_model
from config.logging_config import get_logger
from services.search_service import BraveSearchService

logger = get_logger("agent_tools")

# Shared search service instance (rate-limited singleton)
_search_service: BraveSearchService | None = None


def get_search_service() -> BraveSearchService:
    """Get or create the shared BraveSearchService instance."""
    global _search_service
    if _search_service is None:
        _search_service = BraveSearchService()
    return _search_service


@tool
async def brave_search(query: str) -> dict | None:
    """Execute a web search via Brave Search API with rate limiting.

    Args:
        query: The search query string.

    Returns:
        Search results dict or None on failure.
    """
    service = get_search_service()
    return await service.search(query)


@tool
async def embed_text(text: str) -> list[float]:
    """Generate embedding vector for text using Azure AI Foundry.

    Args:
        text: The text to embed.

    Returns:
        Embedding vector (1536 dimensions).
    """
    model = get_embedding_model()
    embedding = await model.aembed_query(text)
    return embedding


async def embed_texts_batch(texts: list[str]) -> list[list[float]]:
    """Generate embeddings for multiple texts in a batch.

    Not a @tool — used directly by DedupAgent for efficiency.

    Args:
        texts: List of texts to embed.

    Returns:
        List of embedding vectors.
    """
    model = get_embedding_model()
    embeddings = await model.aembed_documents(texts)
    return embeddings
