from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str
    app_env: str = "production"
    jwt_secret: str = Field(min_length=32)
    jwt_ttl_minutes: int = 60
    cookie_secure: bool = False
    login_max_failures: int = 5
    login_ip_max_failures: int = 30
    login_window_minutes: int = 15
    login_lockout_minutes: int = 15
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from: str = ""
    smtp_tls: bool = True
    public_base_url: str = ""
    attachments_dir: str = "/data/adjuntos"
    attachment_max_bytes: int = 5_242_880
    attachment_max_per_ticket: int = 5
    attachment_max_per_comment: int = 3


@lru_cache
def get_settings() -> Settings:
    return Settings()
