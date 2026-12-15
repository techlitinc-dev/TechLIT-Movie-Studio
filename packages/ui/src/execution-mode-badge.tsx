export interface ExecutionModeBadgeProps {
  mode: "local" | "cloud";
}

export function ExecutionModeBadge({ mode }: ExecutionModeBadgeProps) {
  return (
    <span className={`techlit-badge techlit-badge--${mode}`}>
      {mode === "cloud" ? "Cloud ready" : "Local mode"}
    </span>
  );
}
