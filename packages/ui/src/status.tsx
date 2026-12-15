export interface CloudModeBadgeProps {
  mode: "local" | "cloud";
}

export function CloudModeBadge({ mode }: CloudModeBadgeProps) {
  return (
    <span className={`techlit-badge ${mode === "cloud" ? "techlit-badge--accent" : ""}`}>
      {mode === "cloud" ? "Cloud ready" : "Local mode"}
    </span>
  );
}

export interface BudgetMeterProps {
  label: string;
  usedPercent: number;
  detail: string;
}

export function BudgetMeter({ label, usedPercent, detail }: BudgetMeterProps) {
  const normalized = Math.max(0, Math.min(100, usedPercent));
  return (
    <div className="techlit-budget-meter">
      <div style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
        <strong>{label}</strong>
        <span>{detail}</span>
      </div>
      <div aria-label={`${label} ${normalized}% used`} aria-valuemax={100} aria-valuemin={0} aria-valuenow={normalized} className="techlit-budget-meter__bar" role="progressbar">
        <span style={{ width: `${normalized}%` }} />
      </div>
    </div>
  );
}
