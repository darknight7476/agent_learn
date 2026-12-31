from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[1]


class Setting(BaseSettings):
    COLLECTION_NAME: str
    VECTOR_SIZE: int
    QDRANT_PATH: str
    BATCH_SIZE: int
    CHUNK_SIZE: int
    CHUNK_OVERLAP: int
    MODEL_NAME: str
    model_config = SettingsConfigDict(env_file=BASE_DIR / '.env', env_file_encoding='utf-8', extra='ignore')
    CROSS_MODEL_NAME: str


setting = Setting()

