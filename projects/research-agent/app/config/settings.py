from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]


class Setting(BaseSettings):
    DEEPSEEK_API_KEY: str | None = None
    DEEPSEEK_URL: str | None = None
    DEEPSEEK_MODEL: str = 'deepseek-flash'
    TAVILY_API_KEY: str | None = None
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", env_file_encoding='utf-8', extra="ignore")

    def model_post_init(self, __context) -> None:
        missing = [
            key
            for key in ("DEEPSEEK_API_KEY", "DEEPSEEK_URL")
            if not getattr(self, key)
        ]
        if missing:
            raise ValueError(
                f"缺少必填配置: {', '.join(missing)}；"
                "请在 .env 或环境变量中设置对应键。"
            )


setting = Setting()
