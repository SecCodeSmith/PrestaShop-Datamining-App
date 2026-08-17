from __future__ import annotations

from sqlalchemy import Boolean, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class SmtpConfig(Base, TimestampMixin):
    """SMTP server settings used to deliver report emails.

    The password is stored Fernet-encrypted.
    """

    __tablename__ = "smtp_config"

    id: Mapped[int] = mapped_column(primary_key=True)
    host: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    port: Mapped[int] = mapped_column(Integer, default=1025, nullable=False)
    username: Mapped[str] = mapped_column(String(255), default="", nullable=False)
    password_enc: Mapped[str] = mapped_column(Text, default="", nullable=False)
    use_tls: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    use_starttls: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    from_email: Mapped[str] = mapped_column(String(255), default="reports@example.com", nullable=False)
    from_name: Mapped[str] = mapped_column(String(255), default="PrestaShop Reports", nullable=False)
