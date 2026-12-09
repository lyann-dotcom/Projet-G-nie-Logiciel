import type { AircraftDetail, FlightStats } from "../types";
import {
  STATUS_LABEL,
  formatAltitude,
  formatDuration,
  formatHeading,
  formatSpeed,
} from "../utils/format";

interface Props {
  aircraft: AircraftDetail;
  stats: FlightStats | null;
}

/** BF2 : fiche d'identité et dernier état connu ; BF5 : statistiques de vol. */
export function AircraftCard({ aircraft, stats }: Props) {
  const last = aircraft.derniere_observation;
  const alerts = aircraft.alertes_actives;
  return (
    <section className="card">
      <h2>{aircraft.callsign ?? aircraft.icao24}</h2>
      <dl className="facts">
        <dt>OACI24</dt>
        <dd>{aircraft.icao24}</dd>
        <dt>Pays</dt>
        <dd>{aircraft.pays_origine ?? "—"}</dd>
        <dt>Altitude</dt>
        <dd>{formatAltitude(last?.altitude)}</dd>
        <dt>Vitesse</dt>
        <dd>{formatSpeed(last?.vitesse)}</dd>
        <dt>Cap</dt>
        <dd>{formatHeading(last?.cap)}</dd>
        <dt>Statut</dt>
        <dd>
          {STATUS_LABEL[aircraft.statut]}
          {alerts > 0 && <span className="pill danger">{alerts} alerte(s)</span>}
        </dd>
      </dl>
      {stats && stats.nb_observations > 0 && (
        <>
          <h3>Statistiques de vol</h3>
          <dl className="facts">
            <dt>Observations</dt>
            <dd>{stats.nb_observations}</dd>
            <dt>Durée</dt>
            <dd>{formatDuration(stats.duree_secondes)}</dd>
            <dt>Distance</dt>
            <dd>{stats.distance_km.toLocaleString("fr-FR")} km</dd>
            <dt>Alt. min / max</dt>
            <dd>
              {formatAltitude(stats.altitude_min)} / {formatAltitude(stats.altitude_max)}
            </dd>
            <dt>Vitesse moy. / max</dt>
            <dd>
              {formatSpeed(stats.vitesse_moyenne)} / {formatSpeed(stats.vitesse_max)}
            </dd>
          </dl>
        </>
      )}
    </section>
  );
}
