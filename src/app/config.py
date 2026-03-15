from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Invoice Structurer API"
    database_url: str = "sqlite:///./invoice_structurer.db"
    enrollment_token_ttl_seconds: int = 1800
    device_token_ttl_seconds: int = 60 * 60 * 24 * 30

    model_config = SettingsConfigDict(
        env_file=".env",
        env_prefix="",
        extra="ignore",
    )


settings = Settings()
