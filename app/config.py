from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    database_url: str = Field(default="sqlite+pysqlite:///./market_alerts.db", alias="DATABASE_URL")
    alpaca_api_key: str = Field(default="", alias="ALPACA_API_KEY")
    alpaca_api_secret: str = Field(default="", alias="ALPACA_API_SECRET")
    alpaca_feed: str = Field(default="iex", alias="ALPACA_FEED")
    telegram_bot_token: str = Field(default="", alias="TELEGRAM_BOT_TOKEN")
    telegram_chat_id: str = Field(default="", alias="TELEGRAM_CHAT_ID")
    admin_password: str = Field(default="change-me", alias="ADMIN_PASSWORD")
    app_timezone: str = Field(default="Asia/Qatar", alias="APP_TIMEZONE")
    default_timeframe: str = Field(default="5Min", alias="DEFAULT_TIMEFRAME")
    cors_origins: str = Field(default="http://localhost:8000", alias="CORS_ORIGINS")

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]
