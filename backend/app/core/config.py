from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "VCTI Agent Backend"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "dev-secret-key"
    jwt_secret_key: str = "change-this-jwt-secret-in-production"
    jwt_expire_minutes: int = 10080

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "agentdb"
    postgres_user: str = "postgres"
    postgres_password: str = "postgres"

    qdrant_path: str = "./data/qdrant"
    qdrant_collection_name: str = "knowledge_base"
    embedding_dimension: int = 384
    documents_path: str = "./data/documents"
    allowed_filesystem_root: str = "."
    rag_chunk_size: int = 800
    rag_chunk_overlap: int = 120
    rag_top_k: int = 4
    embedding_model: str = "all-MiniLM-L6-v2"
    weather_api_key: str = ""
    weather_base_url: str = "https://api.weatherapi.com/v1"
    tavily_api_key: str = ""
    mcp_filesystem_url: str = "http://localhost:8001/mcp"
    mcp_weather_url: str = "http://localhost:8002/mcp"
    mcp_websearch_url: str = "http://localhost:8003/mcp"
    mcp_rag_url: str = "http://localhost:8004/mcp"
    mcp_scraper_url: str = "http://localhost:8005/mcp"

    llm_provider: str = "openrouter"
    openrouter_api_key: str = ""
    openrouter_model: str = "nvidia/nemotron-3-nano-30b-a3b:free"
    groq_api_key: str = ""
    groq_model: str = "openai/gpt-oss-120b"
    gemini_model: str = "gemini-2.5-flash"
    google_api_key: str = ""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    @property
    def database_url(self) -> str:
        return (
            f"postgresql://{self.postgres_user}:{self.postgres_password}@"
            f"{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
