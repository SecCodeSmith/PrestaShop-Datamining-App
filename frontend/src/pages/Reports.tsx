import { useEffect, useState } from "react";

import { api, errorMessage } from "../api/client";
import type { ReportSchedule } from "../types";

const EMPTY = {
  name: "",
  metric: "sales",
  date_rule: "previous_month",
  recipients: "",
  cadence: "monthly",
  day_of_month: 1,
  hour: 7,
  is_active: true,
};

export default function Reports() {
  const [schedules, setSchedules] = useState<ReportSchedule[]>([]);
  const [rules, setRules] = useState<string[]>([]);
  const [form, setForm] = useState({ ...EMPTY });
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busy, setBusy] = useState(false);

  async function refresh() {
    try {
      const [s, r] = await Promise.all([
        api.get<ReportSchedule[]>("/api/reports/schedules"),
        api.get<string[]>("/api/reports/date-rules"),
      ]);
      setSchedules(s.data);
      setRules(r.data);
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  async function create(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setNotice("");
    setBusy(true);
    try {
      await api.post("/api/reports/schedules", {
        ...form,
        recipients: form.recipients
          .split(",")
          .map((s) => s.trim())
          .filter(Boolean),
      });
      setForm({ ...EMPTY });
      setNotice("Harmonogram zapisany.");
      await refresh();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  async function sendNow(id: number) {
    setError("");
    setNotice("");
    try {
      await api.post(`/api/reports/schedules/${id}/send-now`);
      setNotice("Raport wysłany.");
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  async function remove(id: number) {
    setError("");
    try {
      await api.delete(`/api/reports/schedules/${id}`);
      await refresh();
    } catch (err) {
      setError(errorMessage(err));
    }
  }

  return (
    <div>
      <h2 style={{ marginTop: 0 }}>Raporty cykliczne</h2>
      {error && <div className="alert error">{error}</div>}
      {notice && <div className="alert ok">{notice}</div>}

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Nowy harmonogram</h3>
        <form onSubmit={create}>
          <div className="row">
            <div style={{ flex: 2, minWidth: 220 }}>
              <div className="field">
                <label>Nazwa</label>
                <input
                  value={form.name}
                  onChange={(e) => setForm({ ...form, name: e.target.value })}
                  required
                />
              </div>
            </div>
            <div style={{ flex: 2, minWidth: 220 }}>
              <div className="field">
                <label>Odbiorcy (rozdzieleni przecinkami)</label>
                <input
                  value={form.recipients}
                  onChange={(e) => setForm({ ...form, recipients: e.target.value })}
                  placeholder="boss@firma.pl, ja@firma.pl"
                  required
                />
              </div>
            </div>
          </div>
          <div className="row">
            <div style={{ width: 200 }}>
              <div className="field">
                <label>Zakres danych</label>
                <select
                  value={form.date_rule}
                  onChange={(e) => setForm({ ...form, date_rule: e.target.value })}
                >
                  {rules.map((r) => (
                    <option key={r} value={r}>
                      {r}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div style={{ width: 150 }}>
              <div className="field">
                <label>Częstotliwość</label>
                <select
                  value={form.cadence}
                  onChange={(e) => setForm({ ...form, cadence: e.target.value })}
                >
                  <option value="monthly">miesięcznie</option>
                  <option value="weekly">tygodniowo</option>
                  <option value="daily">codziennie</option>
                </select>
              </div>
            </div>
            <div style={{ width: 120 }}>
              <div className="field">
                <label>Dzień miesiąca</label>
                <input
                  type="number"
                  min={1}
                  max={28}
                  value={form.day_of_month}
                  onChange={(e) =>
                    setForm({ ...form, day_of_month: Number(e.target.value) })
                  }
                />
              </div>
            </div>
            <div style={{ width: 100 }}>
              <div className="field">
                <label>Godzina</label>
                <input
                  type="number"
                  min={0}
                  max={23}
                  value={form.hour}
                  onChange={(e) => setForm({ ...form, hour: Number(e.target.value) })}
                />
              </div>
            </div>
          </div>
          <button type="submit" disabled={busy}>
            {busy ? "Zapisywanie…" : "Dodaj harmonogram"}
          </button>
        </form>
      </div>

      <div className="card">
        <h3 style={{ marginTop: 0 }}>Zaplanowane raporty</h3>
        {schedules.length === 0 ? (
          <p className="muted">Brak harmonogramów.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Nazwa</th>
                <th>Zakres</th>
                <th>Kiedy</th>
                <th>Odbiorcy</th>
                <th>Status</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {schedules.map((s) => (
                <tr key={s.id}>
                  <td>{s.name}</td>
                  <td>{s.date_rule}</td>
                  <td>
                    {s.cadence === "monthly"
                      ? `dzień ${s.day_of_month}, ${s.hour}:00`
                      : `${s.cadence}, ${s.hour}:00`}
                  </td>
                  <td>{s.recipients.join(", ")}</td>
                  <td>
                    <span className={`badge ${s.is_active ? "ok" : "off"}`}>
                      {s.is_active ? "aktywny" : "wyłączony"}
                    </span>
                  </td>
                  <td style={{ whiteSpace: "nowrap" }}>
                    <button className="secondary" onClick={() => sendNow(s.id)}>
                      Wyślij teraz
                    </button>{" "}
                    <button className="ghost" onClick={() => remove(s.id)}>
                      Usuń
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  );
}
