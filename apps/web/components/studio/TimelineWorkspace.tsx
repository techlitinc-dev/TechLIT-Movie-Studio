"use client";

import { useEffect, useState } from "react";
import { Badge, Button } from "@techlit/ui";
import { apiFetch } from "@/lib/api";
import type { Asset, Project } from "@/lib/studio-types";

interface TimelineWorkspaceProps {
  project: Project;
}

interface Timeline {
  id: string;
  name: string;
  tracks: Record<string, unknown>;
  status: string;
  locked: boolean;
  content_hash: string;
}

const defaultTracks = {
  video: [],
  audio: [],
  captions: []
};

export function TimelineWorkspace({ project }: TimelineWorkspaceProps) {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [timelines, setTimelines] = useState<Timeline[]>([]);
  const [selectedTimeline, setSelectedTimeline] = useState<Timeline | null>(null);
  const [name, setName] = useState("Pilot assembly");
  const [tracksJson, setTracksJson] = useState(JSON.stringify(defaultTracks, null, 2));
  const [exportResult, setExportResult] = useState<Record<string, unknown> | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function refresh() {
    try {
      const [assetData, timelineData] = await Promise.all([
        apiFetch<Asset[]>(`/v1/assets?workspace_id=${project.workspace_id}&project_id=${project.id}&bucket=assets`),
        apiFetch<Timeline[]>(`/v1/projects/${project.id}/timelines`)
      ]);
      setAssets(assetData);
      setTimelines(timelineData);
      if (!selectedTimeline && timelineData[0]) {
        setSelectedTimeline(timelineData[0]);
        setTracksJson(JSON.stringify(timelineData[0].tracks, null, 2));
      }
      setError(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load timelines.");
    }
  }

  async function createTimeline() {
    try {
      const tracks = JSON.parse(tracksJson) as Record<string, unknown>;
      const created = await apiFetch<Timeline>(`/v1/projects/${project.id}/timelines`, {
        method: "POST",
        body: JSON.stringify({ name, tracks })
      });
      setSelectedTimeline(created);
      setNotice(`Timeline saved: ${created.content_hash.slice(0, 12)}`);
      await refresh();
    } catch (cause) {
      setError(cause instanceof SyntaxError ? "Tracks must be valid JSON." : cause instanceof Error ? cause.message : "Timeline save failed.");
    }
  }

  async function updateTimeline() {
    if (!selectedTimeline) return;
    try {
      const tracks = JSON.parse(tracksJson) as Record<string, unknown>;
      const updated = await apiFetch<Timeline>(`/v1/timelines/${selectedTimeline.id}`, {
        method: "PATCH",
        body: JSON.stringify({ name: selectedTimeline.name, tracks })
      });
      setSelectedTimeline(updated);
      setNotice("Timeline revision updated without mutating source media.");
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Timeline update failed.");
    }
  }

  async function lockTimeline() {
    if (!selectedTimeline) return;
    try {
      const locked = await apiFetch<Timeline>(`/v1/timelines/${selectedTimeline.id}/lock`, {
        method: "POST",
        body: "{}"
      });
      setSelectedTimeline(locked);
      setNotice("Picture lock passed.");
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Picture lock failed.");
    }
  }

  async function exportTimeline() {
    if (!selectedTimeline) return;
    try {
      const result = await apiFetch<Record<string, unknown>>(
        `/v1/timelines/${selectedTimeline.id}/export`,
        { method: "POST", body: "{}" }
      );
      setExportResult(result);
      setNotice("Delivery package created with provenance manifest.");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Export failed.");
    }
  }

  useEffect(() => {
    void refresh();
  }, [project.id]);

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>Timeline & Delivery</h1>
          <p style={{ color: "var(--techlit-text-muted)", margin: "4px 0 0" }}>
            Non-destructive revisions, picture lock, and provenance export.
          </p>
        </div>
        <Badge tone={selectedTimeline?.locked ? "success" : "warning"}>
          {selectedTimeline?.locked ? "Locked" : "Draft"}
        </Badge>
      </div>
      {error ? <p role="alert">{error}</p> : null}
      {notice ? <p style={{ color: "var(--techlit-success)" }}>{notice}</p> : null}
      <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
        <h2 style={{ margin: 0 }}>Revision</h2>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          {timelines.map((timeline) => (
            <button
              aria-pressed={selectedTimeline?.id === timeline.id}
              className="techlit-chip"
              key={timeline.id}
              onClick={() => {
                setSelectedTimeline(timeline);
                setTracksJson(JSON.stringify(timeline.tracks, null, 2));
              }}
              type="button"
            >
              {timeline.name} · {timeline.locked ? "locked" : timeline.status}
            </button>
          ))}
        </div>
        <label className="techlit-field">
          <span>Name</span>
          <input className="techlit-input" onChange={(event) => setName(event.target.value)} value={name} />
        </label>
        <label className="techlit-field">
          <span>Tracks JSON</span>
          <textarea className="techlit-textarea" onChange={(event) => setTracksJson(event.target.value)} style={{ minHeight: 220 }} value={tracksJson} />
        </label>
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          <Button onClick={() => void createTimeline()} variant="primary">Create revision</Button>
          <Button disabled={!selectedTimeline || selectedTimeline.locked} onClick={() => void updateTimeline()}>Save revision</Button>
          <Button disabled={!selectedTimeline || selectedTimeline.locked} onClick={() => void lockTimeline()}>Picture lock</Button>
          <Button disabled={!selectedTimeline?.locked} onClick={() => void exportTimeline()}>Export delivery</Button>
        </div>
        <p style={{ color: "var(--techlit-text-muted)", margin: 0 }}>
          Approved Assets available for picture track: {assets.filter((asset) => asset.review_status === "approved").length}
        </p>
      </section>
      {exportResult ? (
        <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
          <h2 style={{ margin: 0 }}>Delivery manifest</h2>
          <pre className="techlit-card" style={{ margin: 0, overflow: "auto", padding: 12 }}>
            {JSON.stringify(exportResult, null, 2)}
          </pre>
        </section>
      ) : null}
    </div>
  );
}
