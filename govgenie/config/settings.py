"""
Central config — reads from .env automatically.
Import anywhere: from govgenie.config.settings import settings

Why .env and not hardcoded keys?
→ Hardcoded keys in settings.py get committed to GitHub.
→ GitHub bots scan for exposed keys within seconds and abuse them.
→ .env is one extra file, .gitignore keeps it off GitHub forever.
"""
from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    # LLM
    openai_api_key: str = ""
    google_api_key: str = ""
    llm_provider: str = "openai"          # "openai" | "gemini" | "ollama"
    llm_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"

    # Paths
    vector_db_path: str = "data/processed/vector_db"
    raw_data_path: str = "data/raw"
    ds_output_path: str = "data/processed/ds_outputs"  # DS team writes here

    # App
    app_env: str = "development"
    log_level: str = "INFO"

    class Config:
        env_file = ".env"

settings = Settings()
