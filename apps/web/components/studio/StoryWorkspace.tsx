"use client";

import { useEffect, useMemo, useState } from "react";
import { Badge, Button, EmptyState } from "@techlit/ui";
import { apiFetch, DEV_WORKSPACE_ID } from "@/lib/api";
import type { Project, StoryDocument } from "@/lib/studio-types";

const DOCUMENT_TYPES = [
  ["constitution", "Project Constitution"],
  ["story_bible", "Story Bible"],
  ["world_look_bible", "World and Look Bible"],
  ["cast_bible", "Cast Bible"],
  ["asset_registry", "Asset Registry"],
  ["locations_props_bible", "Locations and Props Bible"],
  ["script", "Locked Script"]
] as const;

interface StoryWorkspaceProps {
  slug: string;
}

export function StoryWorkspace({ slug }: StoryWorkspaceProps) {
  const [project, setProject] = useState<Project | null>(null);
  const [documents, setDocuments] = useState<StoryDocument[]>([]);
  const [selectedType, setSelectedType] = useState("constitution");
  const [title, setTitle] = useState("Project Constitution");
  const [contentJson, setContentJson] = useState("{}");
  const [status, setStatus] = useState("draft");
  const [pack, setPack] = useState<Record<string, unknown> | null>(null);
  const [taskOutput, setTaskOutput] = useState<string | null>(null);
  const [command, setCommand] = useState("Find missing assets for this sequence");
  const [proposal, setProposal] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const selectedDocument = useMemo(
    () => documents.find((document) => document.doc_type === selectedType),
    [documents, selectedType]
  );

  async function refresh() {
    try {
      const found = await apiFetch<Project>(
        `/v1/projects/by-slug/${slug}?workspace_id=${DEV_WORKSPACE_ID}`
      );
      setProject(found);
      const docs = await apiFetch<StoryDocument[]>(`/v1/projects/${found.id}/documents`);
      setDocuments(docs);
      const selected = docs.find((document) => document.doc_type === selectedType);
      if (selected) {
        setTitle(selected.title);
        setContentJson(JSON.stringify(selected.content, null, 2));
        setStatus(selected.status);
      }
      setError(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load story workspace.");
    }
  }

  async function saveDocument() {
    if (!project) return;
    try {
      const content = JSON.parse(contentJson) as Record<string, unknown>;
      await apiFetch(`/v1/projects/${project.id}/documents`, {
        method: "POST",
        body: JSON.stringify({ doc_type: selectedType, title, content, status })
      });
      setNotice(`${title} revision saved.`);
      await refresh();
    } catch (cause) {
      setError(cause instanceof SyntaxError ? "Content must be valid JSON." : cause instanceof Error ? cause.message : "Save failed.");
    }
  }

  async function previewPack() {
    if (!project) return;
    try {
      const result = await apiFetch<Record<string, unknown>>("/v1/knowledge-packs:preview", {
        method: "POST",
        body: JSON.stringify({ task_type: "video", project_id: project.id })
      });
      setPack(result);
      setNotice(`Knowledge pack ${String(result.pack_hash).slice(0, 12)} loaded.`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Knowledge preview failed.");
    }
  }

  async function runBreakdown() {
    if (!project) return;
    try {
      const result = await apiFetch<Record<string, unknown>>("/v1/ai/tasks", {
        method: "POST",
        body: JSON.stringify({ task_type: "breakdown", project_id: project.id })
      });
      setTaskOutput(JSON.stringify(result.output, null, 2));
      setNotice("Breakdown task completed with a scoped knowledge pack.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Breakdown failed.");
    }
  }

  async function askDirector() {
    if (!project) return;
    try {
      const result = await apiFetch<Record<string, unknown>>("/v1/ai-director/proposals", {
        method: "POST",
        body: JSON.stringify({ project_id: project.id, command, payload: {} })
      });
      setProposal(result);
      setNotice("AI Director proposal created. It has no side effects until explicitly applied.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "AI Director failed.");
    }
  }

  useEffect(() => {
    void refresh();
  }, [slug, selectedType]);

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>Story & Knowledge</h1>
          <p style={{ color: "var(--techlit-text-muted)", margin: "4px 0 0" }}>
            Scoped documents, breakdown tasks, and reviewable AI Director proposals.
          </p>
        </div>
        <Badge tone="accent">{documents.length} document(s)</Badge>
      </div>
      {error ? <p role="alert">{error}</p> : null}
      {notice ? <p style={{ color: "var(--techlit-success)" }}>{notice}</p> : null}
      <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
        <h2 style={{ margin: 0 }}>Knowledge documents</h2>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          {DOCUMENT_TYPES.map(([docType, label]) => (
            <button
              aria-pressed={selectedType === docType}
              className="techlit-chip"
              key={docType}
              onClick={() => setSelectedType(docType)}
              type="button"
            >
              {label}
            </button>
          ))}
        </div>
        <div className="techlit-quick-grid">
          <label className="techlit-field">
            <span>Document type</span>
            <input className="techlit-input" readOnly value={selectedType} />
          </label>
          <label className="techlit-field">
            <span>Title</span>
            <input
              className="techlit-input"
              onChange={(event) => setTitle(event.target.value)}
              value={title}
            />
          </label>
          <label className="techlit-field">
            <span>Status</span>
            <select
              className="techlit-select"
              onChange={(event) => setStatus(event.target.value)}
              value={status}
            >
              <option value="draft">Draft</option>
              <option value="locked">Locked</option>
            </select>
          </label>
        </div>
        <label className="techlit-field">
          <span>Structured JSON content</span>
          <textarea
            className="techlit-textarea"
            onChange={(event) => setContentJson(event.target.value)}
            style={{ minHeight: 220 }}
            value={contentJson}
          />
        </label>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          <Button disabled={!project} onClick={() => void saveDocument()} variant="primary">
            Save revision
          </Button>
          <Button disabled={!project} onClick={() => void previewPack()}>
            Preview knowledge pack
          </Button>
          <Button disabled={!project} onClick={() => void runBreakdown()}>
            Run breakdown
          </Button>
        </div>
        {selectedDocument ? (
          <p style={{ color: "var(--techlit-text-muted)", margin: 0 }}>
            Current revision r{selectedDocument.revision} · {selectedDocument.status} ·{" "}
            {selectedDocument.content_hash.slice(0, 16)}
          </p>
        ) : null}
      </section>
      {pack ? (
        <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
          <h2 style={{ margin: 0 }}>Knowledge pack preview</h2>
          <p style={{ color: "var(--techlit-text-muted)", margin: 0 }}>
            Hash: {String(pack.pack_hash)} · Records:{" "}
            {Array.isArray(pack.records) ? pack.records.length : 0}
          </p>
          <div style={{ display: "grid", gap: 8 }}>
            {Array.isArray(pack.records)
              ? pack.records.slice(0, 8).map((record) => {
                  const item = record as { order: number; title: string; inclusion_reason: string };
                  return (
                    <div className="techlit-card" key={item.order} style={{ padding: 10 }}>
                      <strong>
                        {item.order}. {item.title}
                      </strong>
                      <div style={{ color: "var(--techlit-text-muted)" }}>{item.inclusion_reason}</div>
                    </div>
                  );
                })
              : null}
          </div>
        </section>
      ) : null}
      <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
        <h2 style={{ margin: 0 }}>AI Director</h2>
        <label className="techlit-field">
          <span>Director command</span>
          <input
            className="techlit-input"
            onChange={(event) => setCommand(event.target.value)}
            value={command}
          />
        </label>
        <Button disabled={!project} onClick={() => void askDirector()}>
          Create proposal
        </Button>
        {proposal ? (
          <pre className="techlit-card" style={{ margin: 0, overflow: "auto", padding: 12 }}>
            {JSON.stringify(proposal, null, 2)}
          </pre>
        ) : null}
      </section>
      {taskOutput ? (
        <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
          <h2 style={{ margin: 0 }}>Breakdown output</h2>
          <pre className="techlit-card" style={{ margin: 0, overflow: "auto", padding: 12 }}>
            {taskOutput}
          </pre>
        </section>
      ) : null}
      {documents.length === 0 ? (
        <EmptyState
          description="Create the Constitution, Story Bible, Look Bible, Cast Bible, Registry, and Locations/Props Bible."
          title="Build the knowledge stack"
        />
      ) : null}
    </div>
  );
}
