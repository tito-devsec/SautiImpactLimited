from collections.abc import Iterator
from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: SecretStr
    encryption_key: SecretStr | None = None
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
