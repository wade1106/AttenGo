"""Application configuration."""
import os
from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    # Database
    database_url: str = "postgresql://postgres:root@127.0.0.1:65432/postgres"
    db_host: str = "127.0.0.1"
    db_port: int = 65432
    db_name: str = "postgres"
    db_user: str = "postgres"
    db_password: str = "root"

    # Redis
    redis_url: str = "redis://127.0.0.1:6379/0"
    redis_host: str = "127.0.0.1"
    redis_port: int = 6379
    redis_db: int = 0

    # JWT
    jwt_secret: str = "your-secret-key-change-in-production"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 1440

    # LINE
    line_channel_id: Optional[str] = None
    line_channel_secret: Optional[str] = None
    line_channel_access_token: Optional[str] = None
    liff_id: Optional[str] = None

    # AI Model Configuration
    llm_provider: str = "ollama"
    llm_model: str = "qwen2.5:14b"
    llm_base_url: str = "http://localhost:11434"
    llm_timeout: int = 25

    embedding_provider: str = "ollama"
    embedding_model: str = "bge-m3"
    embedding_base_url: str = "http://localhost:11434"
    embedding_dimensions: int = 1024

    openai_api_key: Optional[str] = None

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    debug: bool = True

    # RAG
    rag_top_k: int = 5
    rag_chunk_size: int = 500
    rag_chunk_overlap: int = 50
    max_upload_size_mb: int = 10

    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()