"use client";

import { useEffect, useState } from "react";
import { Badge, Button } from "@techlit/ui";
import { apiFetch } from "@/lib/api";
import type { Project } from "@/lib/studio-types";

interface SequenceWorkspaceProps {
  project: Project;
}

export function SequenceWorkspace({ project }: SequenceWorkspaceProps) {
  const [status, setStatus] = useState<Record<string, unknown> | null>(null);
  const [gate, setGate] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function refresh() {
    try {
      const result = await apiFetch<Record<string, unknown>>(
        `/v1/projects/${project.id}/sequence-status`
      );
      setStatus(result);
      setError(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load sequence status.");
    }
  }

  async function runGate() {
    try {
      const result = await apiFetch<Record<string, unknown>>(
        `/v1/projects/${project.id}/pilot-gate`,
        { method: "POST", body: "{}" }
      );
      setGate(result);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Pilot gate failed.");
    }
  }

  useEffect(() => {
    void refresh();
  }, [project.id]);

  const blockers = Array.isArray(status?.blockers) ? (status.blockers as string[]) : [];

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>Sequence Production</h1>
          <p style={{ color: "var(--techlit-text-muted)", margin: "4px 0 0" }}>
            Bibles, Elements, shot cards, prompts, stale state, and pilot readiness.
          </p>
        </div>
        <Badge tone={blockers.length ? "warning" : "success"}>
          {blockers.length ? "Blocked" : "Ready"}
        </Badge>
      </div>
      {error ? <p role="alert">{error}</p> : null}
      <section className="techlit-quick-grid">
        <article className="techlit-card" style={{ padding: 16 }}>
          <strong>Documents</strong>
          <p style={{ fontSize: 28, margin: "8px 0 0" }}>{String(status?.document_count ?? 0)}</p>
        </article>
        <article className="techlit-card" style={{ padding: 16 }}>
          <strong>Elements</strong>
          <p style={{ fontSize: 28, margin: "8px 0 0" }}>{String(status?.element_count ?? 0)}</p>
        </article>
        <article className="techlit-card" style={{ padding: 16 }}>
          <strong>Shot cards</strong>
          <p style={{ fontSize: 28, margin: "8px 0 0" }}>{String(status?.shot_count ?? 0)}</p>
        </article>
        <article className="techlit-card" style={{ padding: 16 }}>
          <strong>Prompts</strong>
          <p style={{ fontSize: 28, margin: "8px 0 0" }}>{String(status?.prompt_count ?? 0)}</p>
        </article>
      </section>
      <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
        <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 8 }}>
          <h2 style={{ margin: 0 }}>Pilot gate</h2>
          <Button onClick={() => void runGate()} variant="primary">
            Run pilot gate
          </Button>
        </div>
        {blockers.length ? (
          <div style={{ display: "grid", gap: 8 }}>
            {blockers.map((blocker) => (
              <div className="techlit-card" key={blocker} style={{ padding: 10 }}>
                {blocker}
              </div>
            ))}
          </div>
        ) : (
          <p style={{ color: "var(--techlit-success)", margin: 0 }}>
            Sequence has the required knowledge records, Elements, Assets, and shot cards.
          </p>
        )}
        {gate ? (
          <pre className="techlit-card" style={{ margin: 0, overflow: "auto", padding: 12 }}>
            {JSON.stringify(gate, null, 2)}
          </pre>
        ) : null}
      </section>
    </div>
  );
}
