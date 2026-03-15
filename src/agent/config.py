from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


class AgentSettings(BaseSettings):
    api_base_url: str = "http://127.0.0.1:8000"
    enrollment_token: str = ""
    device_name: str = "default-device"
    watch_dir: str = "./watch"
    output_dir: str = "./output"
    state_db_path: str = "./agent-state.db"

    model_config = SettingsConfigDict(env_file=".env.agent", env_prefix="AGENT_", extra="ignore")


settings = AgentSettings()
Path(settings.watch_dir).mkdir(parents=True, exist_ok=True)
Path(settings.output_dir).mkdir(parents=True, exist_ok=True)
