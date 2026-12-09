import L from "leaflet";
import "leaflet/dist/leaflet.css";
import { useEffect } from "react";
import { CircleMarker, MapContainer, Polyline, Popup, TileLayer, useMap } from "react-leaflet";
import type { Trajectory } from "../types";
import { formatTime } from "../utils/format";

const SEVERITY_COLOR = { FAIBLE: "#d99a00", MOYEN: "#e8590c", CRITIQUE: "#c92a2a" } as const;

function FitBounds({ positions }: { positions: [number, number][] }) {
  const map = useMap();
  useEffect(() => {
    if (positions.length > 0) map.fitBounds(L.latLngBounds(positions), { padding: [30, 30] });
  }, [map, positions]);
  return null;
}

/** BF4 : trajectoire sous forme de polyligne, avec départ, position actuelle et alertes. */
export function TrajectoryMap({ trajectory }: { trajectory: Trajectory }) {
  const positions = trajectory.points.map((p) => [p.latitude, p.longitude] as [number, number]);
  const start = positions[0];
  const end = positions[positions.length - 1];

  return (
    <div className="map-wrapper">
      <MapContainer center={end ?? [46.6, 2.5]} zoom={6} scrollWheelZoom className="map">
        <TileLayer
          attribution='&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>'
          url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
        />
        <FitBounds positions={positions} />
        {positions.length > 1 && <Polyline positions={positions} pathOptions={{ color: "#1c7ed6", weight: 3 }} />}
        {start && (
          <CircleMarker center={start} radius={6} pathOptions={{ color: "#2b8a3e", fillOpacity: 1 }}>
            <Popup>Départ de la période</Popup>
          </CircleMarker>
        )}
        {end && (
          <CircleMarker center={end} radius={7} pathOptions={{ color: "#1864ab", fillOpacity: 1 }}>
            <Popup>Dernière position connue</Popup>
          </CircleMarker>
        )}
        {trajectory.alertes.map(
          (a) =>
            a.latitude !== null &&
            a.longitude !== null && (
              <CircleMarker
                key={a.id}
                center={[a.latitude, a.longitude]}
                radius={9}
                pathOptions={{ color: SEVERITY_COLOR[a.criticite], fillOpacity: 0.85 }}
              >
                <Popup>
                  <strong>{a.code_regle}</strong> — {a.criticite}
                  <br />
                  {a.message}
                  <br />
                  {formatTime(a.horodatage)}
                </Popup>
              </CircleMarker>
            ),
        )}
      </MapContainer>
      {positions.length === 0 && <p className="muted overlay">Aucune position sur cette période.</p>}
    </div>
  );
}
