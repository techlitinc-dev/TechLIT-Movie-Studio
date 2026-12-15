"use client";

import { useEffect, useState } from "react";
import { Badge, Button } from "@techlit/ui";
import { apiFetch, DEV_WORKSPACE_ID } from "@/lib/api";
import type {
  CloudPod,
  CloudSession,
  LoRAImportRecord,
  Project,
  WorkflowRelease
} from "@/lib/studio-types";

export function CloudSettingsWorkspace() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [pods, setPods] = useState<CloudPod[]>([]);
  const [selectedPodId, setSelectedPodId] = useState("");
  const [session, setSession] = useState<CloudSession | null>(null);
  const [releases, setReleases] = useState<WorkflowRelease[]>([]);
  const [readiness, setReadiness] = useState<Record<string, Record<string, unknown>>>({});
  const [loras, setLoras] = useState<LoRAImportRecord[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [loraForm, setLoraForm] = useState({
    sourceUrl: "https://civitai.red/models/qualified-lora",
    displayName: "",
    intendedWorkflow: "h3-image-t2i-v1",
    licenseConfirmed: true
  });

  async function refresh() {
    try {
      const [projectData, podData, releaseData, loraData] = await Promise.all([
        apiFetch<Project[]>(`/v1/projects?workspace_id=${DEV_WORKSPACE_ID}`),
        apiFetch<CloudPod[]>("/v1/runpods"),
        apiFetch<WorkflowRelease[]>(`/v1/workflow-releases?workspace_id=${DEV_WORKSPACE_ID}`),
        apiFetch<LoRAImportRecord[]>("/v1/lora-imports")
      ]);
      setProjects(projectData);
      setPods(podData);
      setReleases(releaseData);
      setLoras(loraData);
      if (!selectedProjectId && projectData[0]) setSelectedProjectId(projectData[0].id);
      if (!selectedPodId && podData[0]) setSelectedPodId(podData[0].id);
      setError(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load cloud settings.");
    }
  }

  async function createSession(createPod: boolean) {
    if (!selectedProjectId) return;
    try {
      const result = await apiFetch<CloudSession>(
        `/v1/projects/${selectedProjectId}/cloud-session`,
        {
          method: "POST",
          body: JSON.stringify({
            project_id: selectedProjectId,
            desired_mode: "cloud",
            idempotency_key: `ui-cloud-${crypto.randomUUID()}`,
            create_pod: createPod,
            selected_pod_id: createPod ? null : selectedPodId,
            budget_ok: true,
            license_ok: true,
            preflight_ok: true
          })
        }
      );
      setSession(result);
      setNotice(
        createPod
          ? `Created Pod ${result.selected_pod_id ?? "unknown"} from template ${result.managed_template_id}.`
          : `Bound selected Pod ${result.selected_pod_id ?? "unknown"}.`
      );
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Cloud session failed.");
    }
  }

  async function reconcileSession() {
    if (!session) return;
    try {
      const result = await apiFetch<Record<string, unknown>>(
        `/v1/cloud-sessions/${session.id}/reconcile`,
        { method: "POST", body: "{}" }
      );
      setNotice(
        `Reconciled template cleanup. Deleted Pods: ${String(
          (result.deleted_pods as string[]).join(", ") || "none"
        )}.`
      );
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Cloud reconciliation failed.");
    }
  }

  async function checkReadiness(release: WorkflowRelease) {
    try {
      const result = await apiFetch<Record<string, unknown>>(
        `/v1/workflow-releases/${release.id}/readiness`
      );
      setReadiness((current) => ({ ...current, [release.id]: result }));
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Readiness check failed.");
    }
  }

  async function importLoRA() {
    try {
      const created = await apiFetch<LoRAImportRecord>("/v1/lora-imports", {
        method: "POST",
        body: JSON.stringify({
          workspace_id: DEV_WORKSPACE_ID,
          project_id: selectedProjectId || null,
          source_url: loraForm.sourceUrl,
          display_name: loraForm.displayName || "Imported LoRA",
          intended_workflow: loraForm.intendedWorkflow,
          license_confirmed: loraForm.licenseConfirmed
        })
      });
      const downloaded = await apiFetch<LoRAImportRecord>(
        `/v1/lora-imports/${created.id}/download`,
        { method: "POST", body: "{}" }
      );
      setNotice(`LoRA imported to ${String(downloaded.manifest.volume_path)}.`);
      setLoraForm((form) => ({ ...form, displayName: "" }));
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "LoRA import failed.");
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>Cloud Execution</h1>
          <p style={{ color: "var(--techlit-text-muted)", margin: "4px 0 0" }}>
            Managed RunPod template bii5d425kp, persistent volume, workflow readiness, and LoRA import.
          </p>
        </div>
        <Badge tone="accent">20-minute cleanup</Badge>
      </div>
      {error ? <p role="alert">{error}</p> : null}
      {notice ? <p style={{ color: "var(--techlit-success)" }}>{notice}</p> : null}
      <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
        <h2 style={{ margin: 0 }}>RunPod session</h2>
        <div className="techlit-quick-grid">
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
          <label className="techlit-field">
            <span>Existing Pod</span>
            <select
              className="techlit-select"
              onChange={(event) => setSelectedPodId(event.target.value)}
              value={selectedPodId}
            >
              {pods.map((pod) => (
                <option key={pod.id} value={pod.id}>
                  {pod.name} · {pod.runtime_state}
                </option>
              ))}
            </select>
          </label>
        </div>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          <Button onClick={() => void createSession(true)} variant="primary">
            Create managed Pod
          </Button>
          <Button disabled={!selectedPodId} onClick={() => void createSession(false)}>
            Use selected Pod
          </Button>
          <Button disabled={!session} onClick={() => void reconcileSession()}>
            Reconcile cleanup
          </Button>
        </div>
        {session ? (
          <p style={{ color: "var(--techlit-text-muted)", margin: 0 }}>
            Session {session.state} · Pod {session.selected_pod_id ?? "none"} · Volume{" "}
            {session.network_volume_id ?? "template-managed"}
          </p>
        ) : null}
      </section>
      <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
        <h2 style={{ margin: 0 }}>Workflow releases</h2>
        {releases.map((release) => {
          const state = readiness[release.id];
          return (
            <div className="techlit-card" key={release.id} style={{ display: "grid", gap: 8, padding: 12 }}>
              <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 8 }}>
                <strong>{release.name}</strong>
                <Badge tone={release.status === "qualified" ? "success" : "warning"}>
                  {release.status}
                </Badge>
              </div>
              <code>{release.release_id}</code>
              <span style={{ color: "var(--techlit-text-muted)" }}>
                {release.model_id} · ComfyUI {release.comfyui_version}
              </span>
              {state ? (
                <span style={{ color: state.status === "pass" ? "var(--techlit-success)" : "var(--techlit-danger)" }}>
                  Readiness: {String(state.status)} ·{" "}
                  {Array.isArray(state.reasons) && state.reasons.length
                    ? String((state.reasons as string[]).join("; "))
                    : "model files verified"}
                </span>
              ) : null}
              <div>
                <Button onClick={() => void checkReadiness(release)}>Check readiness</Button>
              </div>
            </div>
          );
        })}
        {releases.length === 0 ? (
          <p style={{ color: "var(--techlit-text-muted)" }}>No workflow releases registered.</p>
        ) : null}
      </section>
      <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
        <h2 style={{ margin: 0 }}>Civitai LoRA import</h2>
        <div className="techlit-quick-grid">
          <label className="techlit-field">
            <span>Source URL</span>
            <input
              className="techlit-input"
              onChange={(event) => setLoraForm((form) => ({ ...form, sourceUrl: event.target.value }))}
              value={loraForm.sourceUrl}
            />
          </label>
          <label className="techlit-field">
            <span>Display name</span>
            <input
              className="techlit-input"
              onChange={(event) => setLoraForm((form) => ({ ...form, displayName: event.target.value }))}
              value={loraForm.displayName}
            />
          </label>
          <label className="techlit-field">
            <span>Intended workflow</span>
            <input
              className="techlit-input"
              onChange={(event) =>
                setLoraForm((form) => ({ ...form, intendedWorkflow: event.target.value }))
              }
              value={loraForm.intendedWorkflow}
            />
          </label>
          <label className="techlit-field">
            <span>License confirmed</span>
            <select
              className="techlit-select"
              onChange={(event) =>
                setLoraForm((form) => ({ ...form, licenseConfirmed: event.target.value === "true" }))
              }
              value={String(loraForm.licenseConfirmed)}
            >
              <option value="true">Yes</option>
              <option value="false">No</option>
            </select>
          </label>
        </div>
        <div>
          <Button disabled={!loraForm.licenseConfirmed} onClick={() => void importLoRA()} variant="primary">
            Import to network volume
          </Button>
        </div>
        <div style={{ display: "grid", gap: 8 }}>
          {loras.map((lora) => (
            <div className="techlit-card" key={lora.id} style={{ padding: 10 }}>
              <strong>{lora.display_name}</strong>
              <div style={{ color: "var(--techlit-text-muted)" }}>
                {lora.state} · {String(lora.manifest.volume_path ?? lora.manifest.volume_directory ?? "queued")}
              </div>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}
