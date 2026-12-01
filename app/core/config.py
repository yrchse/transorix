from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class EnvironmentSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


class AppSettings(EnvironmentSettings):
    database_url: SecretStr


class MigrationSettings(EnvironmentSettings):
    migration_database_url: SecretStr