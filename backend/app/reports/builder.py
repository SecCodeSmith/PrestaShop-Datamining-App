"""Build a report: a period-comparison chart PNG (matplotlib) + an HTML body.

Email clients cannot run ECharts/JS, so the report chart is rendered server-side as a PNG
and embedded via a CID reference. The same numbers power the interactive ECharts view.
"""
from __future__ import annotations

import base64
import io
from dataclasses import dataclass

import matplotlib

matplotlib.use("Agg")  # headless backend; must be set before pyplot import
import matplotlib.dates as mdates  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from datetime import date  # noqa: E402

from app.schemas.metrics import ComparisonSeries  # noqa: E402

_CURRENT_COLOR = "#1f77d6"
_PREVIOUS_COLOR = "#aecbea"


@dataclass
class RenderedReport:
    subject: str
    html: str
    chart_png: bytes
    chart_cid: str = "period-chart"


def render_chart_png(series: ComparisonSeries) -> bytes:
    x = [date.fromisoformat(d) for d in series.labels]
    fig, ax = plt.subplots(figsize=(10, 4.2), dpi=130)

    ax.plot(x, series.current, color=_CURRENT_COLOR, linewidth=2.2, label="Sprzedaż")
    ax.plot(
        x,
        series.previous,
        color=_PREVIOUS_COLOR,
        linewidth=2.2,
        label="Sprzedaż (poprzedni okres)",
    )
    ax.fill_between(x, series.current, color=_CURRENT_COLOR, alpha=0.06)

    ax.set_title("Sprzedaż — bieżący vs poprzedni okres", fontsize=13, loc="left")
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    ax.grid(True, axis="y", alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m-%d"))
    fig.autofmt_xdate(rotation=30, ha="right")
    fig.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png", bbox_inches="tight")
    plt.close(fig)
    return buf.getvalue()


def _pct_change(current: float, previous: float) -> str:
    if previous == 0:
        return "—" if current == 0 else "+∞%"
    change = (current - previous) / previous * 100
    sign = "+" if change >= 0 else ""
    return f"{sign}{change:.1f}%"


def build_report(series: ComparisonSeries, title: str = "Raport sprzedaży") -> RenderedReport:
    png = render_chart_png(series)
    b64 = base64.b64encode(png).decode()
    delta = _pct_change(series.current_total, series.previous_total)

    html = f"""\
<!doctype html>
<html lang="pl">
<head><meta charset="utf-8"><title>{title}</title></head>
<body style="font-family:Arial,Helvetica,sans-serif;color:#1f2937;margin:0;padding:24px;">
  <h2 style="margin:0 0 4px 0;">{title}</h2>
  <p style="color:#6b7280;margin:0 0 16px 0;">
    Okres {series.date_from} → {series.date_to}
    (poprzedni: {series.prev_date_from} → {series.prev_date_to})
  </p>
  <table style="border-collapse:collapse;margin-bottom:16px;">
    <tr>
      <td style="padding:8px 16px;background:#f3f4f6;border-radius:8px;">
        <div style="font-size:12px;color:#6b7280;">Sprzedaż (bieżący)</div>
        <div style="font-size:22px;font-weight:700;">{series.current_total:,.2f}</div>
      </td>
      <td style="width:12px;"></td>
      <td style="padding:8px 16px;background:#f3f4f6;border-radius:8px;">
        <div style="font-size:12px;color:#6b7280;">Sprzedaż (poprzedni)</div>
        <div style="font-size:22px;font-weight:700;">{series.previous_total:,.2f}</div>
      </td>
      <td style="width:12px;"></td>
      <td style="padding:8px 16px;background:#eef6ff;border-radius:8px;">
        <div style="font-size:12px;color:#6b7280;">Zmiana</div>
        <div style="font-size:22px;font-weight:700;">{delta}</div>
      </td>
    </tr>
  </table>
  <img src="cid:period-chart" alt="Wykres sprzedaży" style="max-width:100%;height:auto;"/>
  <img src="data:image/png;base64,{b64}" alt="" style="display:none;"/>
  <p style="color:#9ca3af;font-size:12px;margin-top:16px;">
    Źródło danych: {series.source}. Wygenerowano automatycznie przez PrestaShop Datamining App.
  </p>
</body>
</html>
"""
    subject = f"{title}: {series.date_from} → {series.date_to} ({delta})"
    return RenderedReport(subject=subject, html=html, chart_png=png)
