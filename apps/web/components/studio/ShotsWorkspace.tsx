"use client";

import { useEffect, useState } from "react";
import { Badge, Button, EmptyState } from "@techlit/ui";
import { apiFetch, DEV_WORKSPACE_ID } from "@/lib/api";
import type { Project, PromptVersion, ShotCard, StoryDocument } from "@/lib/studio-types";

interface ShotsWorkspaceProps {
  slug: string;
}

export function ShotsWorkspace({ slug }: ShotsWorkspaceProps) {
  const [project, setProject] = useState<Project | null>(null);
  const [shots, setShots] = useState<ShotCard[]>([]);
  const [documents, setDocuments] = useState<StoryDocument[]>([]);
  const [selectedShot, setSelectedShot] = useState<ShotCard | null>(null);
  const [prompts, setPrompts] = useState<PromptVersion[]>([]);
  const [selectedPrompt, setSelectedPrompt] = useState<PromptVersion | null>(null);
  const [patchSection, setPatchSection] = useState("");
  const [patchContent, setPatchContent] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [form, setForm] = useState({
    sceneId: "S045",
    shotId: "S045B",
    action: "Maya waits beside the rear door.",
    dialogue: "Stay quiet.",
    characters: "@char_maya_larkin",
    location: "Warehouse interior",
    objective: "Make the guard leave the room",
    beats: "listen, press, relent",
    fov: "47"
  });

  async function refresh(selectFirst = false) {
    try {
      const found = await apiFetch<Project>(
        `/v1/projects/by-slug/${slug}?workspace_id=${DEV_WORKSPACE_ID}`
      );
      setProject(found);
      const [shotData, documentData] = await Promise.all([
        apiFetch<ShotCard[]>(`/v1/projects/${found.id}/shot-cards`),
        apiFetch<StoryDocument[]>(`/v1/projects/${found.id}/documents`)
      ]);
      setShots(shotData);
      setDocuments(documentData);
      const nextShot = selectFirst ? (shotData[0] ?? null) : selectedShot ?? shotData[0] ?? null;
      setSelectedShot(nextShot);
      if (nextShot) {
        const promptData = await apiFetch<PromptVersion[]>(`/v1/shot-cards/${nextShot.id}/prompts`);
        setPrompts(promptData);
        setSelectedPrompt(promptData[0] ?? null);
      } else {
        setPrompts([]);
        setSelectedPrompt(null);
      }
      setError(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load shot cards.");
    }
  }

  async function createShot() {
    if (!project) return;
    try {
      await apiFetch(`/v1/projects/${project.id}/shot-cards`, {
        method: "POST",
        body: JSON.stringify({
          scene_id: form.sceneId,
          shot_id: form.shotId,
          material: {
            action: form.action,
            dialogue: form.dialogue,
            characters: form.characters.split(",").map((item) => item.trim()).filter(Boolean),
            location: form.location
          },
          direction: {
            objective: form.objective,
            beats: form.beats.split(",").map((item) => item.trim()).filter(Boolean)
          },
          camera: { fov: Number(form.fov), shot_size: "grounded medium" },
          edit: { cut: "HARD CUT", pace: "controlled" },
          execution: { route: "minimax_h3_ref2va" }
        })
      });
      setNotice(`${form.shotId} saved.`);
      await refresh(true);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Shot save failed.");
    }
  }

  async function compile(lane: "image" | "video" | "acting") {
    if (!selectedShot) return;
    try {
      const prompt = await apiFetch<PromptVersion>(
        `/v1/shot-cards/${selectedShot.id}/prompts/${lane}/compile`,
        { method: "POST", body: "{}" }
      );
      setNotice(`${lane} prompt r${prompt.revision} compiled.`);
      await refresh();
      setSelectedPrompt(prompt);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Prompt compile failed.");
    }
  }

  async function patchPrompt() {
    if (!selectedPrompt) return;
    try {
      const prompt = await apiFetch<PromptVersion>(`/v1/prompt-versions/${selectedPrompt.id}`, {
        method: "PATCH",
        body: JSON.stringify({ section: patchSection, content: patchContent })
      });
      setNotice(`Prompt section patched. New hash ${prompt.prompt_hash.slice(0, 12)}.`);
      setSelectedPrompt(prompt);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Prompt patch failed.");
    }
  }

  async function applyScriptChangeSet() {
    if (!project) return;
    const script = documents.find((document) => document.doc_type === "script");
    if (!script) {
      setError("Locked script record is required before change control.");
      return;
    }
    try {
      const change = await apiFetch<Record<string, unknown>>("/v1/change-sets", {
        method: "POST",
        body: JSON.stringify({
          project_id: project.id,
          reason: "Script edit after lock; dependents marked stale.",
          record_type: "script",
          record_id: script.id,
          payload: { scene_id: selectedShot?.scene_id ?? form.sceneId }
        })
      });
      const applied = await apiFetch<Record<string, unknown>>(
        `/v1/change-sets/${String(change.id)}/apply`,
        { method: "POST", body: "{}" }
      );
      setNotice(`Change set applied to ${(applied.affected as { shot_cards: string[] }).shot_cards.length} shot(s).`);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Change set failed.");
    }
  }

  useEffect(() => {
    void refresh(true);
  }, [slug]);

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>Shot Cards & Prompt Workbench</h1>
          <p style={{ color: "var(--techlit-text-muted)", margin: "4px 0 0" }}>
            Material, direction, camera, edit, prompt lanes, and stale impact tracking.
          </p>
        </div>
        <Badge tone={selectedShot?.stale ? "danger" : "success"}>
          {selectedShot?.stale ? "Stale" : "Current"}
        </Badge>
      </div>
      {error ? <p role="alert">{error}</p> : null}
      {notice ? <p style={{ color: "var(--techlit-success)" }}>{notice}</p> : null}
      <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
        <h2 style={{ margin: 0 }}>Create shot card</h2>
        <div className="techlit-quick-grid">
          <label className="techlit-field">
            <span>Scene</span>
            <input className="techlit-input" onChange={(event) => setForm((value) => ({ ...value, sceneId: event.target.value }))} value={form.sceneId} />
          </label>
          <label className="techlit-field">
            <span>Shot</span>
            <input className="techlit-input" onChange={(event) => setForm((value) => ({ ...value, shotId: event.target.value }))} value={form.shotId} />
          </label>
          <label className="techlit-field">
            <span>Characters</span>
            <input className="techlit-input" onChange={(event) => setForm((value) => ({ ...value, characters: event.target.value }))} value={form.characters} />
          </label>
          <label className="techlit-field">
            <span>FOV</span>
            <input className="techlit-input" onChange={(event) => setForm((value) => ({ ...value, fov: event.target.value }))} value={form.fov} />
          </label>
        </div>
        <div className="techlit-quick-grid">
          <label className="techlit-field">
            <span>Action</span>
            <input className="techlit-input" onChange={(event) => setForm((value) => ({ ...value, action: event.target.value }))} value={form.action} />
          </label>
          <label className="techlit-field">
            <span>Exact dialogue</span>
            <input className="techlit-input" onChange={(event) => setForm((value) => ({ ...value, dialogue: event.target.value }))} value={form.dialogue} />
          </label>
          <label className="techlit-field">
            <span>Location</span>
            <input className="techlit-input" onChange={(event) => setForm((value) => ({ ...value, location: event.target.value }))} value={form.location} />
          </label>
          <label className="techlit-field">
            <span>Objective</span>
            <input className="techlit-input" onChange={(event) => setForm((value) => ({ ...value, objective: event.target.value }))} value={form.objective} />
          </label>
        </div>
        <label className="techlit-field">
          <span>Beats</span>
          <input className="techlit-input" onChange={(event) => setForm((value) => ({ ...value, beats: event.target.value }))} value={form.beats} />
        </label>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          <Button disabled={!project} onClick={() => void createShot()} variant="primary">
            Save shot card
          </Button>
          <Button disabled={!project} onClick={() => void applyScriptChangeSet()}>
            Mark script dependents stale
          </Button>
        </div>
      </section>
      <section className="techlit-quick-grid">
        {shots.map((shot) => (
          <button
            aria-pressed={selectedShot?.id === shot.id}
            className="techlit-quick-card"
            key={shot.id}
            onClick={() => {
              setSelectedShot(shot);
              void refresh();
            }}
            type="button"
          >
            <Badge tone={shot.stale ? "danger" : "accent"}>{shot.stale ? "STALE" : shot.status}</Badge>
            <strong>{shot.shot_id}</strong>
            <span>{String(shot.material.action ?? "No action")}</span>
          </button>
        ))}
      </section>
      {selectedShot ? (
        <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
          <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 8 }}>
            <h2 style={{ margin: 0 }}>{selectedShot.shot_id} prompt compiler</h2>
            <div style={{ display: "flex", gap: 8 }}>
              {(["image", "video", "acting"] as const).map((lane) => (
                <Button key={lane} onClick={() => void compile(lane)}>
                  Compile {lane}
                </Button>
              ))}
            </div>
          </div>
          <div style={{ display: "grid", gap: 8 }}>
            {prompts.map((prompt) => (
              <button
                aria-pressed={selectedPrompt?.id === prompt.id}
                className="techlit-card"
                key={prompt.id}
                onClick={() => setSelectedPrompt(prompt)}
                style={{ color: "inherit", padding: 12, textAlign: "left" }}
                type="button"
              >
                <strong>
                  {prompt.lane} r{prompt.revision} · {prompt.approval_status} ·{" "}
                  {prompt.prompt_hash.slice(0, 12)}
                </strong>
                <div style={{ color: "var(--techlit-text-muted)" }}>
                  Audit: {String(prompt.audit.status)} · Stale: {String(prompt.stale)}
                </div>
              </button>
            ))}
          </div>
          {selectedPrompt ? (
            <>
              <pre className="techlit-card" style={{ margin: 0, overflow: "auto", padding: 12, whiteSpace: "pre-wrap" }}>
                {selectedPrompt.content}
              </pre>
              <div className="techlit-quick-grid">
                <label className="techlit-field">
                  <span>Section to patch</span>
                  <input className="techlit-input" onChange={(event) => setPatchSection(event.target.value)} placeholder="ACTIVE REFERENCES" value={patchSection} />
                </label>
                <label className="techlit-field">
                  <span>Patch content</span>
                  <input className="techlit-input" onChange={(event) => setPatchContent(event.target.value)} value={patchContent} />
                </label>
              </div>
              <div>
                <Button disabled={!patchSection || !patchContent} onClick={() => void patchPrompt()} variant="primary">
                  Patch section
                </Button>
              </div>
            </>
          ) : null}
        </section>
      ) : (
        <EmptyState description="Create a shot card or run the breakdown agent from the Story workspace." title="No shot selected" />
      )}
    </div>
  );
}
