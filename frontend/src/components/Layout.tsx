import { NavLink, Outlet } from "react-router-dom";

import { useAuth } from "../auth/AuthContext";

export default function Layout() {
  const { user, logout } = useAuth();
  return (
    <div className="app-shell">
      <aside className="sidebar" style={{ display: "flex", flexDirection: "column" }}>
        <h1>PrestaShop<br />Datamining</h1>
        <nav>
          <NavLink to="/" end>
            Dashboard
          </NavLink>
          <NavLink to="/reports">Raporty</NavLink>
          {user?.role === "admin" && <NavLink to="/settings">Ustawienia</NavLink>}
        </nav>
        <div className="spacer" />
        <div className="muted" style={{ color: "#9db8d1", marginBottom: 8 }}>
          {user?.email}
          <br />
          <span className="badge">{user?.role}</span>
        </div>
        <button className="secondary" onClick={logout}>
          Wyloguj
        </button>
      </aside>
      <main className="main">
        <Outlet />
      </main>
    </div>
  );
}
