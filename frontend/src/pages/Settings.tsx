import { useEffect, useState } from "react";

import { api, errorMessage } from "../api/client";
import type {
  ConnectionTestResult,
  PrestashopConnection,
  SmtpConfig,
} from "../types";

export default function Settings() {
  const [smtp, setSmtp] = useState<SmtpConfig | null>(null);
  const [smtpPassword, setSmtpPassword] = useState("");
  const [ps, setPs] = useState<PrestashopConnection | null>(null);
  const [dbPassword, setDbPassword] = useState("");
  const [apiKey, setApiKey] = useState("");
  const [msg, setMsg] = useState<{ kind: "ok" | "error"; text: string } | null>(null);

  async function load() {
    try {
      const [s, p] = await Promise.all([
        api.get<SmtpConfig>("/api/settings/smtp"),
        api.get<PrestashopConnection>("/api/settings/prestashop"),
      ]);
      setSmtp(s.data);
      setPs(p.data);
    } catch (err) {
      setMsg({ kind: "error", text: errorMessage(err) });
    }
  }

  useEffect(() => {
    load();
  }, []);

  async function saveSmtp(e: React.FormEvent) {
    e.preventDefault();
    if (!smtp) return;
    try {
      const body: Record<string, unknown> = { ...smtp };
      if (smtpPassword) body.password = smtpPassword;
      await api.put("/api/settings/smtp", body);
      setSmtpPassword("");
      setMsg({ kind: "ok", text: "Zapisano ustawienia SMTP." });
      await load();
    } catch (err) {
      setMsg({ kind: "error", text: errorMessage(err) });
    }
  }

  async function savePs(e: React.FormEvent) {
    e.preventDefault();
    if (!ps) return;
    try {
      const body: Record<string, unknown> = { ...ps };
      if (dbPassword) body.db_password = dbPassword;
      if (apiKey) body.api_key = apiKey;
      await api.put("/api/settings/prestashop", body);
      setDbPassword("");
      setApiKey("");
      setMsg({ kind: "ok", text: "Zapisano połączenie PrestaShop." });
      await load();
    } catch (err) {
      setMsg({ kind: "error", text: errorMessage(err) });
    }
  }

  async function test(path: "smtp" | "prestashop") {
    try {
      const { data } = await api.post<ConnectionTestResult>(
        `/api/settings/${path}/test`,
      );
      setMsg({
        kind: data.ok ? "ok" : "error",
        text: `[${data.path}] ${data.detail}`,
      });
    } catch (err) {
      setMsg({ kind: "error", text: errorMessage(err) });
    }
  }

  return (
    <div>
      <h2 style={{ marginTop: 0 }}>Ustawienia</h2>
      {msg && <div className={`alert ${msg.kind}`}>{msg.text}</div>}

      {ps && (
        <form className="card" onSubmit={savePs}>
          <h3 style={{ marginTop: 0 }}>Połączenie z PrestaShop</h3>
          <p className="muted">
            Baza danych (tylko do odczytu) jest ścieżką podstawową; Webservice API jest
            używane jako zapasowe.
          </p>
          <div className="row">
            <div style={{ flex: 2, minWidth: 220 }}>
              <div className="field">
                <label>Host bazy danych</label>
                <input
                  value={ps.db_host}
                  onChange={(e) => setPs({ ...ps, db_host: e.target.value })}
                />
              </div>
            </div>
            <div style={{ width: 110 }}>
              <div className="field">
                <label>Port</label>
                <input
                  type="number"
                  value={ps.db_port}
                  onChange={(e) => setPs({ ...ps, db_port: Number(e.target.value) })}
                />
              </div>
            </div>
            <div style={{ width: 150 }}>
              <div className="field">
                <label>Nazwa bazy</label>
                <input
                  value={ps.db_name}
                  onChange={(e) => setPs({ ...ps, db_name: e.target.value })}
                />
              </div>
            </div>
            <div style={{ width: 120 }}>
              <div className="field">
                <label>Prefiks tabel</label>
                <input
                  value={ps.table_prefix}
                  onChange={(e) => setPs({ ...ps, table_prefix: e.target.value })}
                />
              </div>
            </div>
          </div>
          <div className="row">
            <div style={{ width: 200 }}>
              <div className="field">
                <label>Użytkownik (read-only)</label>
                <input
                  value={ps.db_user}
                  onChange={(e) => setPs({ ...ps, db_user: e.target.value })}
                />
              </div>
            </div>
            <div style={{ width: 220 }}>
              <div className="field">
                <label>Hasło {ps.db_password_set && "(ustawione)"}</label>
                <input
                  type="password"
                  placeholder={ps.db_password_set ? "•••••• (bez zmian)" : ""}
                  value={dbPassword}
                  onChange={(e) => setDbPassword(e.target.value)}
                />
              </div>
            </div>
          </div>
          <div className="row">
            <div style={{ flex: 2, minWidth: 260 }}>
              <div className="field">
                <label>API URL (Webservice)</label>
                <input
                  value={ps.api_url}
                  onChange={(e) => setPs({ ...ps, api_url: e.target.value })}
                  placeholder="https://sklep.pl"
                />
              </div>
            </div>
            <div style={{ width: 260 }}>
              <div className="field">
                <label>API Key {ps.api_key_set && "(ustawiony)"}</label>
                <input
                  type="password"
                  placeholder={ps.api_key_set ? "•••••• (bez zmian)" : ""}
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                />
              </div>
            </div>
          </div>
          <button type="submit">Zapisz</button>{" "}
          <button type="button" className="secondary" onClick={() => test("prestashop")}>
            Testuj połączenie
          </button>
        </form>
      )}

      {smtp && (
        <form className="card" onSubmit={saveSmtp}>
          <h3 style={{ marginTop: 0 }}>Serwer SMTP (raporty)</h3>
          <div className="row">
            <div style={{ flex: 2, minWidth: 220 }}>
              <div className="field">
                <label>Host</label>
                <input
                  value={smtp.host}
                  onChange={(e) => setSmtp({ ...smtp, host: e.target.value })}
                />
              </div>
            </div>
            <div style={{ width: 110 }}>
              <div className="field">
                <label>Port</label>
                <input
                  type="number"
                  value={smtp.port}
                  onChange={(e) => setSmtp({ ...smtp, port: Number(e.target.value) })}
                />
              </div>
            </div>
          </div>
          <div className="row">
            <div style={{ width: 200 }}>
              <div className="field">
                <label>Użytkownik</label>
                <input
                  value={smtp.username}
                  onChange={(e) => setSmtp({ ...smtp, username: e.target.value })}
                />
              </div>
            </div>
            <div style={{ width: 220 }}>
              <div className="field">
                <label>Hasło {smtp.password_set && "(ustawione)"}</label>
                <input
                  type="password"
                  placeholder={smtp.password_set ? "•••••• (bez zmian)" : ""}
                  value={smtpPassword}
                  onChange={(e) => setSmtpPassword(e.target.value)}
                />
              </div>
            </div>
          </div>
          <div className="row">
            <div style={{ width: 220 }}>
              <div className="field">
                <label>Nadawca (e-mail)</label>
                <input
                  value={smtp.from_email}
                  onChange={(e) => setSmtp({ ...smtp, from_email: e.target.value })}
                />
              </div>
            </div>
            <div style={{ width: 220 }}>
              <div className="field">
                <label>Nazwa nadawcy</label>
                <input
                  value={smtp.from_name}
                  onChange={(e) => setSmtp({ ...smtp, from_name: e.target.value })}
                />
              </div>
            </div>
            <div style={{ display: "flex", gap: 16, alignItems: "center", marginTop: 22 }}>
              <label style={{ display: "flex", gap: 6, alignItems: "center" }}>
                <input
                  type="checkbox"
                  style={{ width: "auto" }}
                  checked={smtp.use_starttls}
                  onChange={(e) => setSmtp({ ...smtp, use_starttls: e.target.checked })}
                />
                STARTTLS
              </label>
              <label style={{ display: "flex", gap: 6, alignItems: "center" }}>
                <input
                  type="checkbox"
                  style={{ width: "auto" }}
                  checked={smtp.use_tls}
                  onChange={(e) => setSmtp({ ...smtp, use_tls: e.target.checked })}
                />
                SSL/TLS
              </label>
            </div>
          </div>
          <button type="submit">Zapisz</button>{" "}
          <button type="button" className="secondary" onClick={() => test("smtp")}>
            Wyślij testowy e-mail
          </button>
        </form>
      )}
    </div>
  );
}
