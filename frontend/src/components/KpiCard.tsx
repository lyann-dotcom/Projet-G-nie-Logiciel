interface Props {
  label: string;
  value: string | number;
  tone?: "default" | "danger";
}

export function KpiCard({ label, value, tone = "default" }: Props) {
  return (
    <div className={`kpi ${tone}`}>
      <span className="kpi-label">{label}</span>
      <span className="kpi-value">{value}</span>
    </div>
  );
}
