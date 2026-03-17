from pydantic_settings import BaseSettings
from pydantic import field_validator
from typing import Optional
import os

class Settings(BaseSettings):
    app_name: str = "Muhammad Summar Portfolio API"
    app_version: str = "1.0.0"
    debug: bool = False
    secret_key: str = "default-secret-key"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 30
    database_url: str = "sqlite:///./portfolio.db"
    frontend_url: str = "http://localhost:3000"
    mail_username: str = ""
    mail_password: str = ""
    mail_from: str = ""
    mail_port: int = 587
    mail_server: str = "smtp.gmail.com"
    mail_from_name: str = "Muhammad Summar Portfolio"
    mail_starttls: bool = True
    mail_ssl_tls: bool = False
    admin_email: str = ""
    admin_password: str = ""
    max_file_size: int = 5242880
    upload_dir: str = "uploads/"

    @field_validator('database_url')
    @classmethod
    def fix_postgres_url(cls, v):
        if v.startswith('postgres://'):
            return v.replace('postgres://', 'postgresql://', 1)
        return v

    model_config = {"env_file": ".env", "case_sensitive": False}

settings = Settings()
