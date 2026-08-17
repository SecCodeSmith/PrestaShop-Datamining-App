"""PrestaShop Webservice (REST) fallback connector.

Used when the direct DB path is unavailable. The Webservice returns JSON when
``Output-Format: JSON`` is requested and authenticates with the API key as HTTP Basic
username (empty password). We page through ``orders`` filtered by ``date_add`` and
aggregate ``total_paid_real`` per day in Python.
"""
from __future__ import annotations

from datetime import date

import httpx

from app.prestashop.config_provider import PrestashopConfig


class PrestashopAPIError(RuntimeError):
    pass


def _client(cfg: PrestashopConfig) -> httpx.Client:
    return httpx.Client(
        base_url=cfg.api_url.rstrip("/"),
        auth=(cfg.api_key, ""),
        headers={"Output-Format": "JSON", "Io-Format": "JSON"},
        timeout=30.0,
    )


def ping(cfg: PrestashopConfig) -> None:
    if not cfg.has_api:
        raise PrestashopAPIError("PrestaShop Webservice API is not configured")
    with _client(cfg) as client:
        resp = client.get("/api/", params={"ps_method": "HEAD"})
        if resp.status_code >= 400:
            raise PrestashopAPIError(f"Webservice returned HTTP {resp.status_code}")


def sales_per_day(cfg: PrestashopConfig, date_from: date, date_to: date) -> dict[str, float]:
    if not cfg.has_api:
        raise PrestashopAPIError("PrestaShop Webservice API is not configured")

    result: dict[str, float] = {}
    params = {
        "display": "[valid,date_add,total_paid_real]",
        "filter[date_add]": f"[{date_from.isoformat()} 00:00:00,{date_to.isoformat()} 23:59:59]",
        "date": "1",
        "limit": "1000",
    }
    with _client(cfg) as client:
        offset = 0
        while True:
            page = dict(params, limit=f"{offset},1000")
            resp = client.get("/api/orders", params=page)
            if resp.status_code >= 400:
                raise PrestashopAPIError(f"Webservice returned HTTP {resp.status_code}")
            orders = (resp.json() or {}).get("orders", [])
            if not orders:
                break
            for o in orders:
                if str(o.get("valid")) not in ("1", "true", "True"):
                    continue
                day = str(o.get("date_add", ""))[:10]
                if not day:
                    continue
                result[day] = result.get(day, 0.0) + float(o.get("total_paid_real") or 0)
            if len(orders) < 1000:
                break
            offset += 1000
    return result
