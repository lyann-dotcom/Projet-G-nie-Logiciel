import { NavLink } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";

export function Navbar() {
  const { session, isSupervisor, logout } = useAuth();
  if (!session) return null;

  return (
    <header className="navbar">
      <span className="brand">✈ AeroSafe{isSupervisor ? " — Supervision" : ""}</span>
      <nav>
        <NavLink to="/" end>
          Aéronefs
        </NavLink>
        {isSupervisor && <NavLink to="/dashboard">Dashboard</NavLink>}
        {isSupervisor && <NavLink to="/rules">Règles métier</NavLink>}
      </nav>
      <div className="profile">
        <span className="badge">{session.role === "SUPERVISEUR" ? "Superviseur" : "Utilisateur"}</span>
        <button className="btn secondary" onClick={logout}>
          Déconnexion
        </button>
      </div>
    </header>
  );
}
