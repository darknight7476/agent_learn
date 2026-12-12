"""
配置管理
"""

from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    DEEPSEEK_URL: str

    DATABASE_URL: str

    REDIS_URL: str

    DEEPSEEK_API_KEY: str

    DEFAULT_MODEL: str = "deepseek-flash"

    MAX_TOKEN: int = 4096

    TEMPERATURE: float = 1.0

    THINKING: dict = {"type": "enabled"}

    LOG_LEVEL: str = "INFO"

    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", extra="ignore")


settings = Settings()
