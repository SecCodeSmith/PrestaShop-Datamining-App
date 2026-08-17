"""Application configuration, loaded from environment / .env via pydantic-settings."""
from __future__ import annotations

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # --- App DB (PostgreSQL, async) ---
    app_database_url: str = Field(
        default="postgresql+psycopg://psdm:psdm@localhost:5433/psdm",
        alias="APP_DATABASE_URL",
    )

    # --- Security ---
    jwt_secret: str = Field(default="change-me", alias="JWT_SECRET")
    jwt_algorithm: str = Field(default="HS256", alias="JWT_ALGORITHM")
    access_token_expire_minutes: int = Field(default=60, alias="ACCESS_TOKEN_EXPIRE_MINUTES")
    secrets_encryption_key: str = Field(default="", alias="SECRETS_ENCRYPTION_KEY")

    # Argon2id work factors ("strong hash, min 20": time_cost defaults to 20 passes).
    argon2_time_cost: int = Field(default=20, alias="ARGON2_TIME_COST")
    argon2_memory_cost: int = Field(default=19456, alias="ARGON2_MEMORY_COST")
    argon2_parallelism: int = Field(default=1, alias="ARGON2_PARALLELISM")

    # --- Bootstrap admin ---
    first_admin_email: str = Field(default="admin@example.com", alias="FIRST_ADMIN_EMAIL")
    first_admin_password: str = Field(default="changeme123", alias="FIRST_ADMIN_PASSWORD")

    # --- PrestaShop direct DB (read-only) ---
    prestashop_db_host: str = Field(default="", alias="PRESTASHOP_DB_HOST")
    prestashop_db_port: int = Field(default=3306, alias="PRESTASHOP_DB_PORT")
    prestashop_db_name: str = Field(default="", alias="PRESTASHOP_DB_NAME")
    prestashop_db_user: str = Field(default="", alias="PRESTASHOP_DB_USER")
    prestashop_db_password: str = Field(default="", alias="PRESTASHOP_DB_PASSWORD")
    prestashop_db_table_prefix: str = Field(default="ps_", alias="PRESTASHOP_DB_TABLE_PREFIX")
    # Optional full SQLAlchemy URL override for the shop DB (used by the demo SQLite seed).
    # When set, the connector uses it verbatim instead of building a mysql+pymysql URL.
    prestashop_sqlalchemy_url: str = Field(default="", alias="PRESTASHOP_SQLALCHEMY_URL")

    # --- PrestaShop Webservice API (fallback) ---
    prestashop_api_url: str = Field(default="", alias="PRESTASHOP_API_URL")
    prestashop_api_key: str = Field(default="", alias="PRESTASHOP_API_KEY")

    # --- CORS ---
    cors_origins: str = Field(default="http://localhost:5173", alias="CORS_ORIGINS")

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
