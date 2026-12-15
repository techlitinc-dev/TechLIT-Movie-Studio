"use client";

import { useEffect, useState } from "react";
import { Badge, Button } from "@techlit/ui";
import { apiFetch, DEV_WORKSPACE_ID } from "@/lib/api";
import type { Project } from "@/lib/studio-types";

interface OpsReport {
  id: string;
  project_id: string | null;
  kind: string;
  status: string;
  payload: Record<string, unknown>;
  storage_key: string | null;
}

export function OpsWorkspace() {
  const [status, setStatus] = useState<Record<string, unknown> | null>(null);
  const [usage, setUsage] = useState<Record<string, unknown> | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [report, setReport] = useState<OpsReport | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function refresh() {
    try {
      const [statusData, usageData, projectData] = await Promise.all([
        apiFetch<Record<string, unknown>>("/v1/ops/status"),
        apiFetch<Record<string, unknown>>(
          `/v1/ops/usage?workspace_id=${DEV_WORKSPACE_ID}`
        ),
        apiFetch<Project[]>(`/v1/projects?workspace_id=${DEV_WORKSPACE_ID}`)
      ]);
      setStatus(statusData);
      setUsage(usageData);
      setProjects(projectData);
      if (!selectedProjectId && projectData[0]) setSelectedProjectId(projectData[0].id);
      setError(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load operations status.");
    }
  }

  async function backupProject() {
    if (!selectedProjectId) return;
    try {
      const result = await apiFetch<OpsReport>(`/v1/ops/projects/${selectedProjectId}/backups`, {
        method: "POST",
        body: "{}"
      });
      setReport(result);
      setNotice(`Backup ${result.id} created.`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Backup failed.");
    }
  }

  async function launchRehearsal() {
    try {
      const result = await apiFetch<OpsReport>("/v1/ops/launch-rehearsal", {
        method: "POST",
        body: "{}"
      });
      setReport(result);
      setNotice(`Launch rehearsal ${result.status}.`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Launch rehearsal failed.");
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>Operations & Launch</h1>
          <p style={{ color: "var(--techlit-text-muted)", margin: "4px 0 0" }}>
            System status, usage, backups, restore rehearsal, and launch checks.
          </p>
        </div>
        <Badge tone={status?.database === "ready" ? "success" : "danger"}>
          {String(status?.database ?? "checking")}
        </Badge>
      </div>
      {error ? <p role="alert">{error}</p> : null}
      {notice ? <p style={{ color: "var(--techlit-success)" }}>{notice}</p> : null}
      <section className="techlit-quick-grid">
        <article className="techlit-card" style={{ padding: 16 }}>
          <strong>Projects</strong>
          <p style={{ fontSize: 28, margin: "8px 0 0" }}>{String(usage?.project_count ?? 0)}</p>
        </article>
        <article className="techlit-card" style={{ padding: 16 }}>
          <strong>Assets</strong>
          <p style={{ fontSize: 28, margin: "8px 0 0" }}>{String(usage?.asset_count ?? 0)}</p>
        </article>
        <article className="techlit-card" style={{ padding: 16 }}>
          <strong>Storage</strong>
          <p style={{ fontSize: 28, margin: "8px 0 0" }}>{String(usage?.asset_bytes ?? 0)}</p>
        </article>
        <article className="techlit-card" style={{ padding: 16 }}>
          <strong>Jobs</strong>
          <p style={{ fontSize: 28, margin: "8px 0 0" }}>{String(usage?.job_count ?? 0)}</p>
        </article>
      </section>
      <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
        <h2 style={{ margin: 0 }}>Project backup</h2>
        <label className="techlit-field">
          <span>Project</span>
          <select
            className="techlit-select"
            onChange={(event) => setSelectedProjectId(event.target.value)}
            value={selectedProjectId}
          >
            {projects.map((project) => (
              <option key={project.id} value={project.id}>
                {project.title}
              </option>
            ))}
          </select>
        </label>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          <Button disabled={!selectedProjectId} onClick={() => void backupProject()} variant="primary">
            Create backup
          </Button>
          <Button onClick={() => void launchRehearsal()}>Run launch rehearsal</Button>
        </div>
      </section>
      <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
        <h2 style={{ margin: 0 }}>System details</h2>
        <pre className="techlit-card" style={{ margin: 0, overflow: "auto", padding: 12 }}>
          {JSON.stringify(status, null, 2)}
        </pre>
      </section>
      {report ? (
        <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
          <h2 style={{ margin: 0 }}>Latest Ops report</h2>
          <pre className="techlit-card" style={{ margin: 0, overflow: "auto", padding: 12 }}>
            {JSON.stringify(report, null, 2)}
          </pre>
        </section>
      ) : null}
    </div>
  );
}
