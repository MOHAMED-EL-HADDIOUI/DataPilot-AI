from pydantic_settings import BaseSettings
from typing import List, Optional

class Settings(BaseSettings):
    environment: str = "development"
    secret_key: str = "change-me-32-chars-minimum-super-secret-key-1234"
    jwt_secret: str = "change-me-jwt-super-secret-32-chars-min-1234"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 30
    jwt_refresh_expire_days: int = 7
    database_url: str = "sqlite+aiosqlite:///./datapilot.db"
    database_url_sync: str = "sqlite:///./datapilot.db"
    redis_url: str = "redis://localhost:6379/0"
    cors_origins: str = "http://localhost:3000"
    openai_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    anthropic_base_url: Optional[str] = None
    anthropic_auth_token: Optional[str] = None
    anthropic_default_sonnet_model: Optional[str] = None
    google_api_key: Optional[str] = None
    mistral_api_key: Optional[str] = None
    deepseek_api_key: Optional[str] = None
    qwen_api_key: Optional[str] = None
    ollama_base_url: Optional[str] = None
    upload_dir: str = "./data/uploads"
    max_upload_size_mb: int = 50
    analytical_schema: str = "analytics"
    enable_demo_mode: bool = True
    log_level: str = "INFO"
    # Embedding / pgvector
    embedding_provider: str = "openai"
    embedding_model: str = "text-embedding-3-small"
    embedding_dimension: int = 1536
    embedding_api_key: Optional[str] = None
    # Production readiness
    redis_required: bool = False
    require_secure_secrets: bool = False

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()
