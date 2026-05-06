"""AI configuration with Provider Factory pattern.

Supports switching between Ollama (local) and OpenAI (cloud) providers
via environment variables without code changes.
"""
from typing import Union
import httpx

from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_openai import ChatOpenAI, OpenAIEmbeddings

from app.core.config import get_settings

settings = get_settings()


def get_llm() -> Union[ChatOllama, ChatOpenAI]:
    """Get LLM instance based on LLM_PROVIDER environment variable.

    Returns:
        ChatOllama or ChatOpenAI instance
    """
    provider = settings.llm_provider.lower()

    if provider == "ollama":
        return ChatOllama(
            model=settings.llm_model,
            base_url=settings.llm_base_url,
            timeout=settings.llm_timeout,
        )
    elif provider == "openai":
        return ChatOpenAI(
            model=settings.llm_model,
            api_key=settings.openai_api_key,
            timeout=settings.llm_timeout,
        )
    else:
        raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")


def get_embeddings() -> Union[OllamaEmbeddings, OpenAIEmbeddings]:
    """Get Embeddings instance based on EMBEDDING_PROVIDER environment variable.

    Returns:
        OllamaEmbeddings or OpenAIEmbeddings instance
    """
    provider = settings.embedding_provider.lower()

    if provider == "ollama":
        return OllamaEmbeddings(
            model=settings.embedding_model,
            base_url=settings.embedding_base_url,
        )
    elif provider == "openai":
        return OpenAIEmbeddings(
            model=settings.embedding_model,
            api_key=settings.openai_api_key,
        )
    else:
        raise ValueError(f"Unsupported embedding provider: {settings.embedding_provider}")


def check_ollama_health() -> bool:
    """Check if Ollama service is accessible.

    Returns:
        True if Ollama is running, False otherwise
    """
    if settings.llm_provider.lower() != "ollama":
        return True  # Not using Ollama, skip check

    try:
        response = httpx.get(
            f"{settings.llm_base_url}/api/tags",
            timeout=5.0
        )
        return response.status_code == 200
    except Exception:
        return False


def get_embedding_dimensions() -> int:
    """Get the configured embedding dimensions.

    Returns:
        Number of dimensions for embedding vectors
    """
    return settings.embedding_dimensions