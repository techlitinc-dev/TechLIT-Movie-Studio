import { ExecutionModeBadge } from "@techlit/ui";
import { FoundationStatus } from "@/components/FoundationStatus";

export default function Home() {
  return (
    <main className="stack">
      <div className="panel stack">
        <ExecutionModeBadge mode="local" />
        <h1>TechLIT AI Movie Studio</h1>
        <p className="muted">
          Phase 00 foundation is running: typed configuration, provider allowlist, durable job
          envelope, local no-Pod policy, artifact storage, and shared contracts.
        </p>
      </div>
      <FoundationStatus />
    </main>
  );
}
