export const formatAltitude = (m: number | null | undefined): string =>
  m == null ? "—" : `${Math.round(m).toLocaleString("fr-FR")} m`;

/** Les vitesses sont stockées en m/s (OpenSky) ; l'interface les affiche en km/h. */
export const msToKmh = (v: number | null | undefined): number | null =>
  v == null ? null : v * 3.6;

export const formatSpeed = (v: number | null | undefined): string =>
  v == null ? "—" : `${Math.round(v * 3.6)} km/h`;

export const formatHeading = (deg: number | null | undefined): string =>
  deg == null ? "—" : `${Math.round(deg)}°`;

export const formatTime = (iso: string): string =>
  new Date(iso).toLocaleTimeString("fr-FR", { hour: "2-digit", minute: "2-digit", second: "2-digit" });

export const formatDateTime = (iso: string | null): string =>
  iso ? new Date(iso).toLocaleString("fr-FR") : "—";

export const formatDuration = (seconds: number): string => {
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  return h > 0 ? `${h} h ${m} min` : `${m} min`;
};

export const STATUS_LABEL = {
  EN_VOL: "En vol",
  AU_SOL: "Au sol",
  HORS_SIGNAL: "Hors signal",
} as const;
