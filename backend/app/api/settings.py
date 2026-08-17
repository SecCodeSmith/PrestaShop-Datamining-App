"""Admin settings: SMTP server + PrestaShop connection, with connection tests."""
from __future__ import annotations

import asyncio
from email.message import EmailMessage

import aiosmtplib
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.crypto import decrypt_secret, encrypt_secret
from app.core.deps import require_admin
from app.db.session import get_db
from app.models.prestashop_connection import PrestashopConnection
from app.models.smtp_config import SmtpConfig
from app.prestashop import api_connector, db_connector
from app.prestashop.config_provider import load_prestashop_config
from app.schemas.settings import (
    ConnectionTestResult,
    PrestashopConnectionIn,
    PrestashopConnectionOut,
    SmtpConfigIn,
    SmtpConfigOut,
)

router = APIRouter(
    prefix="/api/settings", tags=["settings"], dependencies=[Depends(require_admin)]
)


# --------------------------- SMTP ---------------------------
async def _get_or_create_smtp(db: AsyncSession) -> SmtpConfig:
    row = (await db.execute(select(SmtpConfig).order_by(SmtpConfig.id))).scalars().first()
    if row is None:
        row = SmtpConfig()
        db.add(row)
        await db.commit()
        await db.refresh(row)
    return row


def _smtp_out(row: SmtpConfig) -> SmtpConfigOut:
    return SmtpConfigOut(
        host=row.host,
        port=row.port,
        username=row.username,
        password_set=bool(row.password_enc),
        use_tls=row.use_tls,
        use_starttls=row.use_starttls,
        from_email=row.from_email,
        from_name=row.from_name,
    )


@router.get("/smtp", response_model=SmtpConfigOut)
async def get_smtp(db: AsyncSession = Depends(get_db)) -> SmtpConfigOut:
    return _smtp_out(await _get_or_create_smtp(db))


@router.put("/smtp", response_model=SmtpConfigOut)
async def update_smtp(
    payload: SmtpConfigIn, db: AsyncSession = Depends(get_db)
) -> SmtpConfigOut:
    row = await _get_or_create_smtp(db)
    row.host = payload.host
    row.port = payload.port
    row.username = payload.username
    row.use_tls = payload.use_tls
    row.use_starttls = payload.use_starttls
    row.from_email = str(payload.from_email)
    row.from_name = payload.from_name
    if payload.password is not None:  # only overwrite when explicitly provided
        row.password_enc = encrypt_secret(payload.password)
    await db.commit()
    await db.refresh(row)
    return _smtp_out(row)


@router.post("/smtp/test", response_model=ConnectionTestResult)
async def test_smtp(db: AsyncSession = Depends(get_db)) -> ConnectionTestResult:
    row = await _get_or_create_smtp(db)
    if not row.host:
        return ConnectionTestResult(ok=False, path="smtp", detail="SMTP host is not set")
    msg = EmailMessage()
    msg["From"] = f"{row.from_name} <{row.from_email}>"
    msg["To"] = row.from_email
    msg["Subject"] = "PrestaShop Datamining — SMTP test"
    msg.set_content("SMTP connection test OK.")
    try:
        await aiosmtplib.send(
            msg,
            hostname=row.host,
            port=row.port,
            username=row.username or None,
            password=decrypt_secret(row.password_enc) or None,
            use_tls=row.use_tls,
            start_tls=row.use_starttls or None,
            timeout=20,
        )
        return ConnectionTestResult(ok=True, path="smtp", detail="Test email sent")
    except Exception as exc:  # noqa: BLE001 - report the failure detail to the admin
        return ConnectionTestResult(ok=False, path="smtp", detail=str(exc))


# --------------------- PrestaShop connection ---------------------
async def _get_or_create_ps(db: AsyncSession) -> PrestashopConnection:
    row = (
        await db.execute(select(PrestashopConnection).order_by(PrestashopConnection.id))
    ).scalars().first()
    if row is None:
        row = PrestashopConnection()
        db.add(row)
        await db.commit()
        await db.refresh(row)
    return row


def _ps_out(row: PrestashopConnection) -> PrestashopConnectionOut:
    return PrestashopConnectionOut(
        db_host=row.db_host,
        db_port=row.db_port,
        db_name=row.db_name,
        db_user=row.db_user,
        db_password_set=bool(row.db_password_enc),
        table_prefix=row.table_prefix,
        api_url=row.api_url,
        api_key_set=bool(row.api_key_enc),
        is_active=row.is_active,
    )


@router.get("/prestashop", response_model=PrestashopConnectionOut)
async def get_prestashop(db: AsyncSession = Depends(get_db)) -> PrestashopConnectionOut:
    return _ps_out(await _get_or_create_ps(db))


@router.put("/prestashop", response_model=PrestashopConnectionOut)
async def update_prestashop(
    payload: PrestashopConnectionIn, db: AsyncSession = Depends(get_db)
) -> PrestashopConnectionOut:
    row = await _get_or_create_ps(db)
    row.db_host = payload.db_host
    row.db_port = payload.db_port
    row.db_name = payload.db_name
    row.db_user = payload.db_user
    row.table_prefix = payload.table_prefix or "ps_"
    row.api_url = payload.api_url
    if payload.db_password is not None:
        row.db_password_enc = encrypt_secret(payload.db_password)
    if payload.api_key is not None:
        row.api_key_enc = encrypt_secret(payload.api_key)
    await db.commit()
    await db.refresh(row)
    return _ps_out(row)


@router.post("/prestashop/test", response_model=ConnectionTestResult)
async def test_prestashop(db: AsyncSession = Depends(get_db)) -> ConnectionTestResult:
    cfg = await load_prestashop_config(db)
    # Try the DB path first, then the API path.
    if cfg.has_db:
        try:
            await asyncio.to_thread(db_connector.ping, cfg)
            return ConnectionTestResult(ok=True, path="db", detail="Read-only DB reachable")
        except Exception as exc:  # noqa: BLE001
            db_detail = str(exc)
    else:
        db_detail = "DB not configured"

    if cfg.has_api:
        try:
            await asyncio.to_thread(api_connector.ping, cfg)
            return ConnectionTestResult(ok=True, path="api", detail="Webservice reachable")
        except Exception as exc:  # noqa: BLE001
            return ConnectionTestResult(ok=False, path="api", detail=str(exc))

    return ConnectionTestResult(ok=False, path="db", detail=db_detail)
