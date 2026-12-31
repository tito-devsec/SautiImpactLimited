from collections.abc import Iterator
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        extra="ignore",
        secrets_dir="/run/secrets" if Path("/run/secrets").is_dir() else None,
    )
    database_url: SecretStr
    encryption_key: SecretStr | None = None
    previous_encryption_keys: SecretStr | None = None
    previous_sms_encryption_keys: SecretStr | None = None
    rate_limit_key: SecretStr | None = None
    rate_limit_per_minute: int = Field(default=120, ge=1, le=1000)
    scheduler_interval: int = Field(default=60, ge=10, le=3600)
    google_client_id: str = ""
    verification_sms: bool = False
    verification_email: bool = False
    email_mode: Literal["disabled", "test", "live"] = "disabled"
    email_live_approved: bool = False
    smtp_host: str = ""
    smtp_port: int = Field(default=465, ge=1, le=65535)
    smtp_username: str = ""
    smtp_password: SecretStr | None = None
    smtp_sender: str = ""
    email_daily_limit: int = Field(default=100, ge=1, le=1000)
    rights_model_sha256: str = ""
    sms_encryption_key: SecretStr | None = None
    sms_phone_key: SecretStr | None = None
    sms_mode: Literal["disabled", "test", "live"] = "disabled"
    sms_live_approved: bool = False
    nextsms_api_token: SecretStr | None = None
    nextsms_callback_token: SecretStr | None = None
    sms_inbound_token: SecretStr | None = None
    nextsms_test_recipient: str = ""
    nextsms_sender: str = Field(default="", max_length=11)
    sms_stop_number: str = ""
    sms_daily_limit: int = Field(default=100, ge=1, le=10000)
    sms_hour: int = Field(default=9, ge=8, le=17)
    sms_worker_interval: int = Field(default=60, ge=10, le=3600)
    rights_model_path: str = ""
    rights_similarity_threshold: float = Field(default=0.85, gt=0, le=1)
    signing_key: SecretStr | None = None
    environment: Literal["development", "production"] = "development"


@lru_cache
def settings():
    return Settings()


@lru_cache
def engine():
    return create_engine(
        settings().database_url.get_secret_value(), pool_pre_ping=True, hide_parameters=True
    )


def db() -> Iterator[Session]:
    with Session(engine(), expire_on_commit=False) as session, session.begin():
        yield session


def one(s, sql, **params):
    return s.execute(text(sql), params).mappings().one_or_none()


def rows(s, sql, **params):
    return s.execute(text(sql), params).mappings().all()


def execute(s, sql, **params):
    return s.execute(text(sql), params)
