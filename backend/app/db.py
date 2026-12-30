from collections.abc import Iterator
from functools import lru_cache

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import create_engine, text
from sqlalchemy.orm import Session


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")
    database_url: SecretStr
    encryption_key: SecretStr | None = None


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
