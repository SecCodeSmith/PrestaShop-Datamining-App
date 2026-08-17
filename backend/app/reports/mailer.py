"""Send report emails over SMTP using the stored (Fernet-encrypted) SMTP config."""
from __future__ import annotations

from email.message import EmailMessage

import aiosmtplib
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.crypto import decrypt_secret
from app.models.smtp_config import SmtpConfig
from app.reports.builder import RenderedReport


class SmtpNotConfiguredError(RuntimeError):
    pass


async def _load_smtp(db: AsyncSession) -> SmtpConfig:
    cfg = (
        await db.execute(select(SmtpConfig).order_by(SmtpConfig.id))
    ).scalars().first()
    if cfg is None or not cfg.host:
        raise SmtpNotConfiguredError("SMTP is not configured. Set it on the Settings page.")
    return cfg


def _build_message(cfg: SmtpConfig, recipients: list[str], report: RenderedReport) -> EmailMessage:
    msg = EmailMessage()
    msg["From"] = f"{cfg.from_name} <{cfg.from_email}>"
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = report.subject
    msg.set_content(
        "Ten raport wymaga klienta obsługującego HTML. "
        "This report requires an HTML-capable email client."
    )
    msg.add_alternative(report.html, subtype="html")

    # Attach the chart inline so the cid: reference in the HTML resolves.
    html_part = msg.get_payload()[1]
    html_part.add_related(
        report.chart_png, maintype="image", subtype="png", cid=f"<{report.chart_cid}>"
    )
    return msg


async def send_report(db: AsyncSession, recipients: list[str], report: RenderedReport) -> None:
    cfg = await _load_smtp(db)
    message = _build_message(cfg, recipients, report)
    password = decrypt_secret(cfg.password_enc)

    await aiosmtplib.send(
        message,
        hostname=cfg.host,
        port=cfg.port,
        username=cfg.username or None,
        password=password or None,
        use_tls=cfg.use_tls,
        start_tls=cfg.use_starttls or None,
        timeout=30,
    )
