import type {
  Aircraft,
  AircraftDetail,
  Alert,
  Dashboard,
  FlightStats,
  Observation,
  Role,
  Rule,
  Trajectory,
} from "../types";

export class ApiError extends Error {
  constructor(
    public readonly status: number,
    message: string,
  ) {
    super(message);
  }
}

type Json = Record<string, unknown>;

/** Client HTTP typé pour l'API AeroSafe ; le jeton JWT est injecté dans chaque requête. */
export class ApiClient {
  private token: string | null = null;
  private onUnauthorized: () => void = () => undefined;

  constructor(private readonly baseUrl = "/api") {}

  setToken(token: string | null): void {
    this.token = token;
  }

  setUnauthorizedHandler(handler: () => void): void {
    this.onUnauthorized = handler;
  }

  private async request<T>(path: string, init: RequestInit = {}): Promise<T> {
    const headers = new Headers(init.headers);
    if (this.token) headers.set("Authorization", `Bearer ${this.token}`);
    const response = await fetch(`${this.baseUrl}${path}`, { ...init, headers });

    if (!response.ok) {
      let detail = response.statusText;
      try {
        const body = (await response.json()) as { detail?: unknown };
        if (typeof body.detail === "string") detail = body.detail;
      } catch {
        /* corps non JSON */
      }
      if (response.status === 401 && this.token) this.onUnauthorized();
      throw new ApiError(response.status, detail);
    }
    return (await response.json()) as T;
  }

  private json<T>(path: string, method: string, body: Json): Promise<T> {
    return this.request<T>(path, {
      method,
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });
  }

  // --- Authentification ---------------------------------------------------
  login(email: string, password: string): Promise<{ access_token: string; role: Role }> {
    return this.request("/auth/login", {
      method: "POST",
      body: new URLSearchParams({ username: email, password }),
    });
  }

  register(email: string, password: string): Promise<unknown> {
    return this.json("/auth/register", "POST", { email, password });
  }

  // --- Aéronefs -------------------------------------------------------------
  searchAircraft(q: string): Promise<Aircraft[]> {
    return this.request(`/aircraft?${new URLSearchParams({ q, limit: "50" })}`);
  }

  getAircraft(icao24: string): Promise<AircraftDetail> {
    return this.request(`/aircraft/${icao24}`);
  }

  getObservations(icao24: string, hours: number): Promise<Observation[]> {
    return this.request(`/aircraft/${icao24}/observations?hours=${hours}`);
  }

  getTrajectory(icao24: string, hours: number): Promise<Trajectory> {
    return this.request(`/aircraft/${icao24}/trajectory?hours=${hours}`);
  }

  getStats(icao24: string, hours: number): Promise<FlightStats> {
    return this.request(`/aircraft/${icao24}/stats?hours=${hours}`);
  }

  // --- Supervision ------------------------------------------------------------
  getDashboard(): Promise<Dashboard> {
    return this.request("/dashboard");
  }

  getAlerts(acknowledged?: boolean): Promise<Alert[]> {
    const query = acknowledged === undefined ? "" : `?acknowledged=${acknowledged}`;
    return this.request(`/alerts${query}`);
  }

  acknowledgeAlert(id: number): Promise<Alert> {
    return this.request(`/alerts/${id}/acknowledge`, { method: "POST" });
  }

  getRules(): Promise<Rule[]> {
    return this.request("/rules");
  }

  updateRule(code: string, changes: { seuil?: number; actif?: boolean }): Promise<Rule> {
    return this.json(`/rules/${code}`, "PUT", changes);
  }
}

export const api = new ApiClient();
