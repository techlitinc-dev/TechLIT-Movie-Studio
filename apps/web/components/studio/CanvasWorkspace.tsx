"use client";

import { useState } from "react";
import { Badge, Button } from "@techlit/ui";
import { apiFetch } from "@/lib/api";
import type { Project } from "@/lib/studio-types";

interface CanvasWorkspaceProps {
  project: Project;
}

const defaultGraph = {
  nodes: [
    {
      id: "image1",
      "type": "h3_image",
      "model_id": "minimax_h3_image",
      "prompt": "A neutral character sheet on a neutral grey background."
    },
    { "id": "output1", "type": "output" }
  ],
  edges: [{ "from": "image1", "to": "output1" }]
};

export function CanvasWorkspace({ project }: CanvasWorkspaceProps) {
  const [name, setName] = useState("Pilot graph");
  const [graphJson, setGraphJson] = useState(JSON.stringify(defaultGraph, null, 2));
  const [targetNodeId, setTargetNodeId] = useState("output1");
  const [savedGraph, setSavedGraph] = useState<Record<string, unknown> | null>(null);
  const [result, setResult] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function saveGraph() {
    try {
      const graph = JSON.parse(graphJson) as Record<string, unknown>;
      const saved = await apiFetch<Record<string, unknown>>("/v1/canvas-graphs", {
        method: "POST",
        body: JSON.stringify({ project_id: project.id, name, graph })
      });
      setSavedGraph(saved);
      setNotice(`Canvas graph validated and saved as ${String(saved.content_hash).slice(0, 12)}.`);
    } catch (cause) {
      setError(cause instanceof SyntaxError ? "Graph must be valid JSON." : cause instanceof Error ? cause.message : "Canvas save failed.");
    }
  }

  async function executeGraph() {
    if (!savedGraph) return;
    try {
      const executed = await apiFetch<Record<string, unknown>>(
        `/v1/canvas-graphs/${String(savedGraph.id)}/execute`,
        {
          method: "POST",
          body: JSON.stringify({ target_node_id: targetNodeId || null })
        }
      );
      setResult(executed);
      setNotice("Canvas execution complete. Cached nodes are reported explicitly.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Canvas execution failed.");
    }
  }

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>Canvas</h1>
          <p style={{ color: "var(--techlit-text-muted)", margin: "4px 0 0" }}>
            Validated node graphs with deterministic execution cache.
          </p>
        </div>
        <Badge tone="accent">Allowed models only</Badge>
      </div>
      {error ? <p role="alert">{error}</p> : null}
      {notice ? <p style={{ color: "var(--techlit-success)" }}>{notice}</p> : null}
      <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
        <div className="techlit-quick-grid">
          <label className="techlit-field">
            <span>Graph name</span>
            <input className="techlit-input" onChange={(event) => setName(event.target.value)} value={name} />
          </label>
          <label className="techlit-field">
            <span>Target node</span>
            <input
              className="techlit-input"
              onChange={(event) => setTargetNodeId(event.target.value)}
              value={targetNodeId}
            />
          </label>
        </div>
        <label className="techlit-field">
          <span>Graph JSON</span>
          <textarea
            className="techlit-textarea"
            onChange={(event) => setGraphJson(event.target.value)}
            style={{ minHeight: 320 }}
            value={graphJson}
          />
        </label>
        <div style={{ display: "flex", gap: 8 }}>
          <Button onClick={() => void saveGraph()} variant="primary">
            Validate & save
          </Button>
          <Button disabled={!savedGraph} onClick={() => void executeGraph()}>
            Execute
          </Button>
        </div>
      </section>
      {result ? (
        <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
          <h2 style={{ margin: 0 }}>Execution result</h2>
          <pre className="techlit-card" style={{ margin: 0, overflow: "auto", padding: 12 }}>
            {JSON.stringify(result, null, 2)}
          </pre>
        </section>
      ) : null}
    </div>
  );
}
