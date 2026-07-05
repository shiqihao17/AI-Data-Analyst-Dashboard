from functools import lru_cache
from pathlib import Path
import os


class Settings:
    app_name: str = "AI Data Analyst Dashboard API"
    app_version: str = "0.1.0"

    def __init__(self) -> None:
        root = Path(__file__).resolve().parents[2]
        self.storage_dir = Path(os.getenv("DATA_STORAGE_DIR", root / ".data"))
        self.uploads_dir = self.storage_dir / "uploads"
        self.metadata_path = self.storage_dir / "metadata.json"
        self.duckdb_path = Path(os.getenv("DUCKDB_PATH", self.storage_dir / "analytics.duckdb"))
        self.llm_provider = os.getenv("LLM_PROVIDER", "mock").lower()
        self.openai_api_key = os.getenv("OPENAI_API_KEY")
        self.openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.cors_origins = [
            origin.strip()
            for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
            if origin.strip()
        ]


@lru_cache
def get_settings() -> Settings:
    settings = Settings()
    settings.uploads_dir.mkdir(parents=True, exist_ok=True)
    settings.storage_dir.mkdir(parents=True, exist_ok=True)
    return settings
