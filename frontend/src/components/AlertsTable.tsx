import { Link } from "react-router-dom";
import type { Alert } from "../types";
import { formatTime } from "../utils/format";

interface Props {
  alerts: Alert[];
  onAcknowledge: (id: number) => void;
}

/** BF7 : journal des alertes avec valeur observée, seuil appliqué et acquittement. */
export function AlertsTable({ alerts, onAcknowledge }: Props) {
  if (alerts.length === 0) return <p className="muted">Aucune alerte.</p>;
  return (
    <div className="table-wrapper">
      <table>
        <thead>
          <tr>
            <th>Heure</th>
            <th>Aéronef</th>
            <th>Règle</th>
            <th>Criticité</th>
            <th>Valeur observée</th>
            <th>Seuil</th>
            <th>Statut</th>
            <th />
          </tr>
        </thead>
        <tbody>
          {alerts.map((a) => (
            <tr key={a.id} className={a.acquittee ? "acked" : ""} title={a.message}>
              <td>{formatTime(a.horodatage)}</td>
              <td>
                <Link to={`/aircraft/${a.icao24}`}>{a.icao24}</Link>
              </td>
              <td>
                <strong>{a.code_regle}</strong>
              </td>
              <td>
                <span className={`pill sev-${a.criticite.toLowerCase()}`}>{a.criticite}</span>
              </td>
              <td>{a.valeur_observee.toFixed(1)}</td>
              <td>{a.seuil_applique}</td>
              <td>{a.acquittee ? "Acquittée" : "Nouvelle"}</td>
              <td>
                {!a.acquittee && (
                  <button className="btn small" onClick={() => onAcknowledge(a.id)}>
                    Acquitter
                  </button>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
