"""Resolve the effective PrestaShop connection config.

Prefers the stored `PrestashopConnection` row (secrets Fernet-decrypted); falls back to
values from the environment (`settings`) when no row exists yet. Returns a plain dataclass
with decrypted credentials for the connectors to use.
"""
from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import settings
from app.core.crypto import decrypt_secret
from app.models.prestashop_connection import PrestashopConnection


@dataclass
class PrestashopConfig:
    db_host: str
    db_port: int
    db_name: str
    db_user: str
    db_password: str
    table_prefix: str
    api_url: str
    api_key: str

    @property
    def has_db(self) -> bool:
        return bool(self.db_host and self.db_name and self.db_user)

    @property
    def has_api(self) -> bool:
        return bool(self.api_url and self.api_key)


async def load_prestashop_config(db: AsyncSession) -> PrestashopConfig:
    row = (
        await db.execute(
            select(PrestashopConnection)
            .where(PrestashopConnection.is_active.is_(True))
            .order_by(PrestashopConnection.id)
        )
    ).scalars().first()

    if row is not None:
        return PrestashopConfig(
            db_host=row.db_host,
            db_port=row.db_port,
            db_name=row.db_name,
            db_user=row.db_user,
            db_password=decrypt_secret(row.db_password_enc),
            table_prefix=row.table_prefix or "ps_",
            api_url=row.api_url,
            api_key=decrypt_secret(row.api_key_enc),
        )

    # Fallback to environment configuration.
    return PrestashopConfig(
        db_host=settings.prestashop_db_host,
        db_port=settings.prestashop_db_port,
        db_name=settings.prestashop_db_name,
        db_user=settings.prestashop_db_user,
        db_password=settings.prestashop_db_password,
        table_prefix=settings.prestashop_db_table_prefix or "ps_",
        api_url=settings.prestashop_api_url,
        api_key=settings.prestashop_api_key,
    )
