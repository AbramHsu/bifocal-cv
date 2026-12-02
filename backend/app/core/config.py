from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    data_dir: Path = Path("data")
    frontend_dist: Path | None = None
    host: str = "127.0.0.1"
    port: int = 8000
    llm_base_url: str = "https://api.deepseek.com"
    llm_api_key: str = ""
    llm_model: str = "deepseek-chat"
    llm_temperature: float = 0.2
    llm_max_tokens: int = 4096
    max_upload_bytes: int = 10 * 1024 * 1024
    upgrade_url: str = ""
    fake_llm: bool = False

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def db_url(self) -> str:
        return f"sqlite:///{(self.data_dir / 'opresume.db').as_posix()}"


@lru_cache
def get_settings() -> Settings:
    return Settings()
