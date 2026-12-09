export type Role = "UTILISATEUR" | "SUPERVISEUR";

export interface Session {
  token: string;
  role: Role;
}

export interface Aircraft {
  icao24: string;
  callsign: string | null;
  pays_origine: string | null;
  derniere_maj: string | null;
}

export interface Observation {
  id: number;
  icao24: string;
  horodatage: string;
  latitude: number;
  longitude: number;
  altitude: number | null;
  vitesse: number | null;
  cap: number | null;
  en_sol: boolean;
}

export interface AircraftDetail extends Aircraft {
  statut: "EN_VOL" | "AU_SOL" | "HORS_SIGNAL";
  alertes_actives: number;
  derniere_observation: Observation | null;
}

export interface TrajectoryPoint {
  horodatage: string;
  latitude: number;
  longitude: number;
  altitude: number | null;
}

export interface TrajectoryAlert {
  id: number;
  code_regle: string;
  criticite: Severity;
  horodatage: string;
  latitude: number | null;
  longitude: number | null;
  message: string;
}

export interface Trajectory {
  icao24: string;
  points: TrajectoryPoint[];
  alertes: TrajectoryAlert[];
}

export interface FlightStats {
  icao24: string;
  nb_observations: number;
  duree_secondes: number;
  distance_km: number;
  altitude_min: number | null;
  altitude_max: number | null;
  altitude_moyenne: number | null;
  vitesse_max: number | null;
  vitesse_moyenne: number | null;
}

export type Severity = "FAIBLE" | "MOYEN" | "CRITIQUE";

export interface Alert {
  id: number;
  icao24: string;
  code_regle: string;
  horodatage: string;
  valeur_observee: number;
  seuil_applique: number;
  criticite: Severity;
  acquittee: boolean;
  message: string;
}

export interface Rule {
  code: string;
  nom: string;
  description: string;
  seuil: number;
  unite: string;
  actif: boolean;
}

export interface Dashboard {
  aeronefs_suivis: number;
  aeronefs_total: number;
  alertes_actives: number;
  regles_actives: number;
  regles_total: number;
  alertes_par_regle: Record<string, number>;
  alertes_recentes: Alert[];
}

export type Period = 1 | 6 | 24;
