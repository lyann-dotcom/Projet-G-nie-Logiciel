import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Observation } from "../types";
import { formatTime, msToKmh } from "../utils/format";

/** BF3 / BF5 : profil altitude (m) et vitesse sol (km/h) en fonction du temps. */
export function TelemetryChart({ observations }: { observations: Observation[] }) {
  const data = observations.map((o) => ({
    time: formatTime(o.horodatage),
    altitude: o.altitude !== null ? Math.round(o.altitude) : null,
    vitesse: msToKmh(o.vitesse) !== null ? Math.round(msToKmh(o.vitesse) as number) : null,
  }));

  if (data.length === 0) return <p className="muted">Aucune observation sur cette période.</p>;

  return (
    <ResponsiveContainer width="100%" height={260}>
      <LineChart data={data} margin={{ top: 8, right: 16, bottom: 0, left: 0 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#dee2e6" />
        <XAxis dataKey="time" minTickGap={40} fontSize={12} />
        <YAxis yAxisId="alt" fontSize={12} unit=" m" width={70} />
        <YAxis yAxisId="spd" orientation="right" fontSize={12} unit=" km/h" width={80} />
        <Tooltip />
        <Legend />
        <Line yAxisId="alt" type="monotone" dataKey="altitude" name="Altitude" stroke="#1c7ed6" dot={false} />
        <Line yAxisId="spd" type="monotone" dataKey="vitesse" name="Vitesse sol" stroke="#e8590c" dot={false} />
      </LineChart>
    </ResponsiveContainer>
  );
}
