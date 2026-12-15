"use client";

import { useEffect, useState } from "react";
import { Badge, Button, Inspector } from "@techlit/ui";
import { apiFetch } from "@/lib/api";
import type { Asset, Project } from "@/lib/studio-types";

interface ReviewWorkspaceProps {
  project: Project;
}

interface QueueItem {
  id: string;
  name: string;
  kind: string;
  review_status: string;
  rights_status: string;
}

interface QueueResponse {
  queues: Record<string, QueueItem[]>;
  unresolved_comment_count: number;
}

export function ReviewWorkspace({ project }: ReviewWorkspaceProps) {
  const [queue, setQueue] = useState<QueueResponse | null>(null);
  const [assets, setAssets] = useState<Asset[]>([]);
  const [selectedAsset, setSelectedAsset] = useState<Asset | null>(null);
  const [comment, setComment] = useState("");
  const [timecode, setTimecode] = useState("00:00:00:00");
  const [sceneId, setSceneId] = useState("S045");
  const [subject, setSubject] = useState("Maya Larkin");
  const [continuityJson, setContinuityJson] = useState(
    '{"wardrobe":"white t-shirt","wounds":"none","props":["blue can"]}'
  );
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function refresh() {
    try {
      const [queueData, assetData] = await Promise.all([
        apiFetch<QueueResponse>(`/v1/projects/${project.id}/review-queue`),
        apiFetch<Asset[]>(`/v1/assets?workspace_id=${project.workspace_id}&project_id=${project.id}&bucket=assets`)
      ]);
      setQueue(queueData);
      setAssets(assetData);
      if (!selectedAsset && assetData[0]) setSelectedAsset(assetData[0]);
      setError(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load review queue.");
    }
  }

  async function addComment() {
    if (!selectedAsset) return;
    try {
      await apiFetch(`/v1/assets/${selectedAsset.id}/comments`, {
        method: "POST",
        body: JSON.stringify({ body: comment, timecode })
      });
      setComment("");
      setNotice("Timecoded comment added.");
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Comment failed.");
    }
  }

  async function decide(status: "approved" | "rejected" | "changes_requested") {
    if (!selectedAsset) return;
    try {
      const continuity = JSON.parse(continuityJson) as Record<string, unknown>;
      await apiFetch(`/v1/assets/${selectedAsset.id}/decision`, {
        method: "POST",
        body: JSON.stringify({ status, scene_id: sceneId, subject, continuity })
      });
      setNotice(`${selectedAsset.name} marked ${status}.`);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Review decision failed.");
    }
  }

  useEffect(() => {
    void refresh();
  }, [project.id]);

  const selectedComments = selectedAsset
    ? assets.find((asset) => asset.id === selectedAsset.id)
    : null;

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>Review</h1>
          <p style={{ color: "var(--techlit-text-muted)", margin: "4px 0 0" }}>
            Timecoded comments, creative decisions, rights blockers, and continuity handoff.
          </p>
        </div>
        <Badge tone="accent">{queue?.unresolved_comment_count ?? 0} unresolved comment(s)</Badge>
      </div>
      {error ? <p role="alert">{error}</p> : null}
      {notice ? <p style={{ color: "var(--techlit-success)" }}>{notice}</p> : null}
      <section className="techlit-quick-grid">
        {Object.entries(queue?.queues ?? {}).map(([name, items]) => (
          <article className="techlit-card" key={name} style={{ display: "grid", gap: 8, padding: 14 }}>
            <strong>{name.replaceAll("_", " ")}</strong>
            {items.slice(0, 4).map((item) => (
              <button
                aria-pressed={selectedAsset?.id === item.id}
                className="techlit-chip"
                key={item.id}
                onClick={() =>
                  setSelectedAsset(assets.find((asset) => asset.id === item.id) ?? null)
                }
                type="button"
              >
                {item.name}
              </button>
            ))}
            {items.length === 0 ? <span style={{ color: "var(--techlit-text-muted)" }}>Clear</span> : null}
          </article>
        ))}
      </section>
      {selectedAsset ? (
        <>
          <section className="techlit-panel" style={{ display: "grid", gap: 12, padding: 16 }}>
            <h2 style={{ margin: 0 }}>Decision for {selectedAsset.name}</h2>
            <div className="techlit-quick-grid">
              <label className="techlit-field">
                <span>Timecode</span>
                <input className="techlit-input" onChange={(event) => setTimecode(event.target.value)} value={timecode} />
              </label>
              <label className="techlit-field">
                <span>Scene</span>
                <input className="techlit-input" onChange={(event) => setSceneId(event.target.value)} value={sceneId} />
              </label>
              <label className="techlit-field">
                <span>Subject</span>
                <input className="techlit-input" onChange={(event) => setSubject(event.target.value)} value={subject} />
              </label>
            </div>
            <label className="techlit-field">
              <span>Outgoing continuity JSON</span>
              <textarea className="techlit-textarea" onChange={(event) => setContinuityJson(event.target.value)} value={continuityJson} />
            </label>
            <label className="techlit-field">
              <span>Comment</span>
              <textarea className="techlit-textarea" onChange={(event) => setComment(event.target.value)} value={comment} />
            </label>
            <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
              <Button onClick={() => void addComment()}>Add comment</Button>
              <Button onClick={() => void decide("approved")} variant="primary">Approve</Button>
              <Button onClick={() => void decide("changes_requested")}>Changes requested</Button>
              <Button onClick={() => void decide("rejected")} variant="danger">Reject</Button>
            </div>
          </section>
          <Inspector
            author="Review queue"
            details={[
              { label: "Review", value: selectedAsset.review_status },
              { label: "Rights", value: selectedAsset.rights_status },
              { label: "Kind", value: selectedAsset.kind },
              { label: "Version", value: String(selectedAsset.version.version) }
            ]}
            onClose={() => setSelectedAsset(null)}
            prompt={selectedComments ? "Asset selected for review." : selectedAsset.name}
            title={selectedAsset.name}
          />
        </>
      ) : null}
    </div>
  );
}
