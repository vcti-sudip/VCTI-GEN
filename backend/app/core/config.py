from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "VCTI Agent Backend"
    app_env: str = "development"
    debug: bool = True
    secret_key: str = "dev-secret-key"

    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_db: str = "agentdb"
    postgres_user: str = "postgres"
    postgres_password: str = "postgres"

    chroma_persist_directory: str = "./data/chroma"
    chroma_collection_name: str = "knowledge_base"

    llm_provider: str = "openrouter"
    openrouter_api_key: str = ""
    openrouter_model: str = "openai/gpt-4o-mini"
    groq_api_key: str = ""
    groq_model: str = "llama-3.1-70b-versatile"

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
