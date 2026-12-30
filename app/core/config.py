# Restrict Kafka network configuration to supported address families.
from typing import Literal
from pathlib import Path
from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class EnvironmentSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


class AppSettings(EnvironmentSettings):
    database_url: SecretStr
    jwt_secret_key: SecretStr = Field(min_length=32)
    jwt_access_token_expire_minutes: int = Field(
    default=15,
    gt=0
)


class MigrationSettings(EnvironmentSettings):
    migration_database_url: SecretStr


class TestDatabaseSettings(EnvironmentSettings):
    """Load isolated database credentials for automated testing."""

    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parents[2] / ".env.test",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    test_database_url: SecretStr
    test_migration_database_url: SecretStr

class KafkaSettings(EnvironmentSettings):
    """Load and validate Kafka client connection settings."""

    kafka_bootstrap_servers: str = Field(
        default="localhost:9092",
        min_length=1,
    )

    kafka_broker_address_family: Literal["any", "v4", "v6"] = "v4"