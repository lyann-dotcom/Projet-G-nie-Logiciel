import { api } from "../api/ApiClient";
import { AlertsTable } from "../components/AlertsTable";
import { KpiCard } from "../components/KpiCard";
import { useAsync } from "../utils/useAsync";

/** Écran 2 du cahier des charges : dashboard de supervision (rafraîchi toutes les 10 s). */
export function DashboardPage() {
  const { data, error, reload } = useAsync(() => api.getDashboard(), [], 10000);

  const acknowledge = async (id: number) => {
    await api.acknowledgeAlert(id);
    reload();
  };

  if (error) return <p className="error page">{error}</p>;
  if (!data) return <p className="muted page">Chargement…</p>;

  return (
    <div className="page">
      <div className="kpis">
        <KpiCard label="Aéronefs suivis (15 min)" value={data.aeronefs_suivis} />
        <KpiCard label="Alertes actives" value={data.alertes_actives} tone={data.alertes_actives > 0 ? "danger" : "default"} />
        <KpiCard label="Règles actives" value={`${data.regles_actives} / ${data.regles_total}`} />
        <KpiCard label="Aéronefs en base" value={data.aeronefs_total} />
      </div>

      <section className="card">
        <h2>Alertes actives par règle</h2>
        <div className="chips">
          {Object.keys(data.alertes_par_regle).length === 0 && <span className="muted">Aucune alerte active.</span>}
          {Object.entries(data.alertes_par_regle).map(([code, count]) => (
            <span key={code} className="pill danger">
              {code} : {count}
            </span>
          ))}
        </div>
      </section>

      <section className="card">
        <h2>Journal des alertes récentes</h2>
        <AlertsTable alerts={data.alertes_recentes} onAcknowledge={(id) => void acknowledge(id)} />
      </section>
    </div>
  );
}
