import { useCallback, useEffect, useState } from "react";

import { api, errorMessage } from "../api/client";
import PeriodComparisonChart from "../components/PeriodComparisonChart";
import type { ComparisonSeries } from "../types";

function isoDaysAgo(days: number): string {
  const d = new Date();
  d.setDate(d.getDate() - days);
  return d.toISOString().slice(0, 10);
}

function pctChange(current: number, previous: number): string {
  if (previous === 0) return current === 0 ? "—" : "+∞%";
  const change = ((current - previous) / previous) * 100;
  return `${change >= 0 ? "+" : ""}${change.toFixed(1)}%`;
}

export default function Dashboard() {
  const [dateFrom, setDateFrom] = useState(isoDaysAgo(13));
  const [dateTo, setDateTo] = useState(isoDaysAgo(0));
  const [data, setData] = useState<ComparisonSeries | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const load = useCallback(
    async (refresh = false) => {
      setLoading(true);
      setError("");
      try {
        const { data } = await api.get<ComparisonSeries>("/api/metrics/sales", {
          params: { date_from: dateFrom, date_to: dateTo, refresh },
        });
        setData(data);
      } catch (err) {
        setError(errorMessage(err));
        setData(null);
      } finally {
        setLoading(false);
      }
    },
    [dateFrom, dateTo],
  );

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <div>
      <h2 style={{ marginTop: 0 }}>Dashboard — sprzedaż</h2>

      <div className="card">
        <div className="row" style={{ alignItems: "flex-end" }}>
          <div style={{ width: 170 }}>
            <label>Od</label>
            <input
              type="date"
              value={dateFrom}
              onChange={(e) => setDateFrom(e.target.value)}
            />
          </div>
          <div style={{ width: 170 }}>
            <label>Do</label>
            <input type="date" value={dateTo} onChange={(e) => setDateTo(e.target.value)} />
          </div>
          <button onClick={() => load(false)} disabled={loading}>
            {loading ? "Ładowanie…" : "Pokaż"}
          </button>
          <button className="secondary" onClick={() => load(true)} disabled={loading}>
            Odśwież dane
          </button>
        </div>
      </div>

      {error && <div className="alert error">{error}</div>}

      {data && (
        <>
          <div className="row" style={{ marginBottom: 20 }}>
            <div className="kpi">
              <div className="label">Sprzedaż (bieżący)</div>
              <div className="value">{data.current_total.toLocaleString("pl-PL")}</div>
            </div>
            <div className="kpi">
              <div className="label">Sprzedaż (poprzedni)</div>
              <div className="value">{data.previous_total.toLocaleString("pl-PL")}</div>
            </div>
            <div className="kpi accent">
              <div className="label">Zmiana</div>
              <div className="value">
                {pctChange(data.current_total, data.previous_total)}
              </div>
            </div>
            <div className="kpi">
              <div className="label">Źródło</div>
              <div className="value" style={{ fontSize: 16, paddingTop: 6 }}>
                {data.source}
              </div>
            </div>
          </div>

          <div className="card">
            <PeriodComparisonChart data={data} />
            <div className="muted">
              Bieżący: {data.date_from} → {data.date_to} · Poprzedni:{" "}
              {data.prev_date_from} → {data.prev_date_to}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
