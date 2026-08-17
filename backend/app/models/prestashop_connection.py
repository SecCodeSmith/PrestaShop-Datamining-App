from __future__ import annotations

from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class PrestashopConnection(Base, TimestampMixin):
    """Singleton-ish config row describing how to reach the PrestaShop store.

    Secrets (db_password, api_key) are stored Fernet-encrypted; never in plaintext.
    """

    __tablename__ = "prestashop_connection"

    id: Mapped[int] = mapped_column(primary_key=True)
    label: Mapped[str] = mapped_column(String(100), default="default", nullable=False)

    # Direct read-only DB (primary path)
    db_host: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    db_port: Mapped[int] = mapped_column(Integer, default=3306, nullable=False)
    db_name: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    db_user: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    db_password_enc: Mapped[str] = mapped_column(Text, default="", nullable=False)
    table_prefix: Mapped[str] = mapped_column(String(32), default="ps_", nullable=False)

    # Webservice API (fallback path)
    api_url: Mapped[str] = mapped_column(String(500), default="", nullable=False)
    api_key_enc: Mapped[str] = mapped_column(Text, default="", nullable=False)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
