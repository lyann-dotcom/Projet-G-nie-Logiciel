import { api } from "../api/ApiClient";
import { RuleEditor } from "../components/RuleEditor";
import { useAsync } from "../utils/useAsync";

export function RulesPage() {
  const { data, error, reload } = useAsync(() => api.getRules(), []);

  const save = async (code: string, changes: { seuil?: number; actif?: boolean }) => {
    await api.updateRule(code, changes);
    reload();
  };

  if (error) return <p className="error page">{error}</p>;
  if (!data) return <p className="muted page">Chargement…</p>;

  return (
    <div className="page">
      <section className="card">
        <h2>Règles métier (R1 à R5)</h2>
        <p className="muted">
          Les seuils sont pris en compte dès le prochain lot d'observations ingéré ; les alertes
          déjà générées conservent le seuil qui était actif.
        </p>
        <div className="table-wrapper">
          <table>
            <thead>
              <tr>
                <th>Code</th>
                <th>Règle</th>
                <th>Seuil</th>
                <th>État</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {data.map((rule) => (
                <RuleEditor key={`${rule.code}-${rule.seuil}`} rule={rule} onSave={save} />
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}
