import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { api } from "../api/ApiClient";
import { AircraftCard } from "../components/AircraftCard";
import { AircraftSearch } from "../components/AircraftSearch";
import { PeriodFilter } from "../components/PeriodFilter";
import { TelemetryChart } from "../components/TelemetryChart";
import { TrajectoryMap } from "../components/TrajectoryMap";
import type { Period } from "../types";
import { useAsync } from "../utils/useAsync";

/** Écran 1 du cahier des charges : fiche aéronef, carte de trajectoire et profil altitude/vitesse. */
export function AircraftPage() {
  const { icao24 } = useParams<{ icao24: string }>();
  const navigate = useNavigate();
  const [period, setPeriod] = useState<Period>(6);

  const detail = useAsync(() => (icao24 ? api.getAircraft(icao24) : Promise.resolve(null)), [icao24], 15000);
  const stats = useAsync(() => (icao24 ? api.getStats(icao24, period) : Promise.resolve(null)), [icao24, period]);
  const trajectory = useAsync(
    () => (icao24 ? api.getTrajectory(icao24, period) : Promise.resolve(null)),
    [icao24, period],
  );
  const observations = useAsync(
    () => (icao24 ? api.getObservations(icao24, period) : Promise.resolve([])),
    [icao24, period],
  );

  return (
    <div className="page">
      <AircraftSearch selected={icao24} onSelect={(id) => navigate(`/aircraft/${id}`)} />

      {!icao24 && <p className="muted">Recherchez un aéronef pour afficher sa fiche et sa trajectoire.</p>}
      {icao24 && detail.error && <p className="error">{detail.error}</p>}

      {icao24 && detail.data && (
        <>
          <div className="toolbar">
            <h2>Période d'analyse</h2>
            <PeriodFilter value={period} onChange={setPeriod} />
          </div>
          <div className="grid-2">
            <AircraftCard aircraft={detail.data} stats={stats.data} />
            <section className="card">
              <h2>Trajectoire</h2>
              {trajectory.data && <TrajectoryMap trajectory={trajectory.data} />}
            </section>
          </div>
          <section className="card">
            <h2>Profil altitude / vitesse</h2>
            <TelemetryChart observations={observations.data ?? []} />
          </section>
        </>
      )}
    </div>
  );
}
