"use client";

import { useEffect, useState } from "react";
import { Badge, Button, EmptyState } from "@techlit/ui";
import { apiFetch, DEV_WORKSPACE_ID } from "@/lib/api";
import type { Asset, ElementRecord, Project } from "@/lib/studio-types";

interface ElementsWorkspaceProps {
  slug: string;
}

export function ElementsWorkspace({ slug }: ElementsWorkspaceProps) {
  const [project, setProject] = useState<Project | null>(null);
  const [assets, setAssets] = useState<Asset[]>([]);
  const [elements, setElements] = useState<ElementRecord[]>([]);
  const [selectedAssetId, setSelectedAssetId] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [form, setForm] = useState({
    category: "character",
    name: "",
    descriptor: "",
    versionLabel: "v1"
  });

  async function refresh() {
    try {
      const found = await apiFetch<Project>(
        `/v1/projects/by-slug/${slug}?workspace_id=${DEV_WORKSPACE_ID}`
      );
      setProject(found);
      const [assetData, elementData] = await Promise.all([
        apiFetch<Asset[]>(`/v1/assets?workspace_id=${DEV_WORKSPACE_ID}&project_id=${found.id}`),
        apiFetch<ElementRecord[]>(
          `/v1/elements?workspace_id=${DEV_WORKSPACE_ID}&project_id=${found.id}`
        )
      ]);
      setAssets(assetData);
      setElements(elementData);
      if (!selectedAssetId && assetData[0]) setSelectedAssetId(assetData[0].id);
      setError(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load Elements.");
    }
  }

  async function createElement() {
    if (!project || !selectedAssetId) return;
    try {
      await apiFetch(`/v1/assets/${selectedAssetId}/create-element`, {
        method: "POST",
        body: JSON.stringify({
          workspace_id: DEV_WORKSPACE_ID,
          project_id: project.id,
          category: form.category,
          name: form.name,
          descriptor: form.descriptor,
          version_label: form.versionLabel
        })
      });
      setNotice(`Element ${form.name} created.`);
      setForm({ category: "character", name: "", descriptor: "", versionLabel: "v1" });
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Element creation failed.");
    }
  }

  async function approve(element: ElementRecord) {
    if (!element.current_version_id) return;
    try {
      await apiFetch(`/v1/element-versions/${element.current_version_id}/approve`, {
        method: "POST",
        body: "{}"
      });
      setNotice(`${element.handle} approved.`);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Approval failed.");
    }
  }

  async function patchDescriptor(element: ElementRecord) {
    if (!element.current_version_id) return;
    const descriptor = window.prompt("New descriptor", element.current_descriptor ?? "");
    if (descriptor === null) return;
    try {
      await apiFetch(`/v1/element-versions/${element.current_version_id}`, {
        method: "PATCH",
        body: JSON.stringify({ descriptor })
      });
      setNotice(`${element.handle} updated.`);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Descriptor update failed.");
    }
  }

  useEffect(() => {
    void refresh();
  }, [slug]);

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>Elements</h1>
          <p style={{ color: "var(--techlit-text-muted)", margin: "4px 0 0" }}>
            Approved identity locks for characters, locations, and props.
          </p>
        </div>
        <Badge tone="accent">{elements.length} Element(s)</Badge>
      </div>
      {error ? <p role="alert">{error}</p> : null}
      {notice ? <p style={{ color: "var(--techlit-success)" }}>{notice}</p> : null}
      <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
        <h2 style={{ margin: 0 }}>Create Element</h2>
        <div className="techlit-quick-grid">
          <label className="techlit-field">
            <span>Source asset</span>
            <select
              className="techlit-select"
              onChange={(event) => setSelectedAssetId(event.target.value)}
              value={selectedAssetId}
            >
              {assets.map((asset) => (
                <option key={asset.id} value={asset.id}>
                  {asset.name}
                </option>
              ))}
            </select>
          </label>
          <label className="techlit-field">
            <span>Category</span>
            <select
              className="techlit-select"
              onChange={(event) => setForm((value) => ({ ...value, category: event.target.value }))}
              value={form.category}
            >
              <option value="character">Character</option>
              <option value="location">Location</option>
              <option value="prop">Prop</option>
            </select>
          </label>
          <label className="techlit-field">
            <span>Name</span>
            <input
              className="techlit-input"
              onChange={(event) => setForm((value) => ({ ...value, name: event.target.value }))}
              value={form.name}
            />
          </label>
          <label className="techlit-field">
            <span>Version</span>
            <input
              className="techlit-input"
              onChange={(event) =>
                setForm((value) => ({ ...value, versionLabel: event.target.value }))
              }
              value={form.versionLabel}
            />
          </label>
        </div>
        <label className="techlit-field">
          <span>Descriptor</span>
          <textarea
            className="techlit-textarea"
            onChange={(event) => setForm((value) => ({ ...value, descriptor: event.target.value }))}
            placeholder="Identity anchors, wardrobe, state, geography, and material notes."
            value={form.descriptor}
          />
        </label>
        <div>
          <Button
            disabled={!selectedAssetId || form.name.trim().length === 0}
            onClick={() => void createElement()}
            variant="primary"
          >
            Create Element
          </Button>
        </div>
      </section>
      <section className="techlit-media-grid">
        {elements.map((element) => (
          <article className="techlit-card" key={element.id} style={{ display: "grid", gap: 10, padding: 14 }}>
            <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 8 }}>
              <Badge tone={element.current_approval_status === "approved" ? "success" : "warning"}>
                {element.category}
              </Badge>
              <Badge>{element.current_approval_status ?? "draft"}</Badge>
            </div>
            <strong style={{ fontSize: 16 }}>{element.name}</strong>
            <code>{element.handle}</code>
            <p style={{ color: "var(--techlit-text-muted)", margin: 0 }}>
              {element.current_descriptor ?? "No descriptor"}
            </p>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
              <Button onClick={() => void patchDescriptor(element)} variant="ghost">
                Edit descriptor
              </Button>
              {element.current_approval_status !== "approved" ? (
                <Button onClick={() => void approve(element)} variant="primary">
                  Approve
                </Button>
              ) : null}
            </div>
          </article>
        ))}
      </section>
      {elements.length === 0 ? (
        <EmptyState
          description="Upload a reference and create the first immutable Element version."
          title="No Elements yet"
        />
      ) : null}
    </div>
  );
}
