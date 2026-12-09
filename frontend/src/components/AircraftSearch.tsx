import { useState } from "react";
import type { FormEvent } from "react";
import { api } from "../api/ApiClient";
import type { Aircraft } from "../types";
import { formatDateTime } from "../utils/format";

interface Props {
  onSelect: (icao24: string) => void;
  selected?: string;
}

/** BF1 : recherche par code OACI24, indicatif (callsign) ou pays d'origine. */
export function AircraftSearch({ onSelect, selected }: Props) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<Aircraft[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  const submit = async (event: FormEvent) => {
    event.preventDefault();
    try {
      setResults(await api.searchAircraft(query.trim()));
      setError(null);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Erreur");
    }
  };

  return (
    <section className="card">
      <form className="search-bar" onSubmit={submit}>
        <input
          value={query}
          onChange={(e) => setQuery(e.target.value)}
          placeholder="OACI24, callsign ou pays (ex. AFR1234, 394a01, France)"
          aria-label="Recherche d'aéronef"
        />
        <button className="btn" type="submit">
          Rechercher
        </button>
      </form>
      {error && <p className="error">{error}</p>}
      {results && results.length === 0 && <p className="muted">Aucun aéronef trouvé.</p>}
      {results && results.length > 0 && (
        <ul className="result-list">
          {results.map((a) => (
            <li key={a.icao24}>
              <button
                className={`result ${a.icao24 === selected ? "active" : ""}`}
                onClick={() => onSelect(a.icao24)}
              >
                <strong>{a.callsign ?? "—"}</strong>
                <span>{a.icao24}</span>
                <span className="muted">{a.pays_origine ?? "—"}</span>
                <span className="muted small">{formatDateTime(a.derniere_maj)}</span>
              </button>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
