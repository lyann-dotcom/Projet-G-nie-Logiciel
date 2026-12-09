import type { Period } from "../types";

const PERIODS: Period[] = [1, 6, 24];

interface Props {
  value: Period;
  onChange: (period: Period) => void;
}

export function PeriodFilter({ value, onChange }: Props) {
  return (
    <div className="segmented" role="group" aria-label="Période">
      {PERIODS.map((p) => (
        <button
          key={p}
          className={p === value ? "active" : ""}
          onClick={() => onChange(p)}
          type="button"
        >
          {p} h
        </button>
      ))}
    </div>
  );
}
