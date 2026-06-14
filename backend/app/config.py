from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent.parent / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Teradata
    td_host: str
    td_user: str
    td_password: str
    td_database: str

    # Ollama
    ollama_base_url: str = "http://localhost:11434"
    ollama_llm_model: str = "qwen2.5:7b"
    ollama_embed_model: str = "bge-m3"

    # Embedding
    embed_dim: int = 1024

    # Watch directories
    sb_root: Path
    sb_inbox: Path
    sb_processing: Path
    sb_archive: Path
    sb_failed: Path
    sb_logs: Path
    sb_library: Path
    sb_projects: Path

    # Chunking
    chunk_tokens: int = 600
    chunk_overlap: int = 80

    # API
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    cors_origins: str = "http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    def ensure_dirs(self) -> None:
        for d in (
            self.sb_root,
            self.sb_inbox,
            self.sb_processing,
            self.sb_archive,
            self.sb_failed,
            self.sb_logs,
            self.sb_library,
            self.sb_projects,
        ):
            d.mkdir(parents=True, exist_ok=True)
        from app.ingestion import taxonomy

        taxonomy.ensure_tree(self.sb_library)


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
