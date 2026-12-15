"use client";

import { useState } from "react";
import { Badge, Button, MediaCard, MediaGrid } from "@techlit/ui";
import { assetBuckets, mediaItems } from "@/lib/studio-mock";

export function AssetsWorkspace() {
  const [bucket, setBucket] = useState("assets");
  return (
    <div className="techlit-assets-layout">
      <aside className="techlit-assets-sidebar" aria-label="Asset buckets">
        <strong style={{ padding: "0 12px" }}>Assets</strong>
        {assetBuckets.map((item) => (
          <button
            aria-current={bucket === item.id ? "page" : undefined}
            key={item.id}
            onClick={() => setBucket(item.id)}
            type="button"
          >
            <span>{item.label}</span>
            <span>{item.count}</span>
          </button>
        ))}
        <div style={{ color: "var(--techlit-text-subtle)", fontSize: 12, fontWeight: 800, padding: "12px 12px 4px", textTransform: "uppercase" }}>
          Tools
        </div>
        {["Images", "Video", "Audio", "Enhanced"].map((label) => (
          <button key={label} onClick={() => setBucket(label.toLowerCase())} type="button">
            <span>{label}</span>
            <span>{mediaItems.length}</span>
          </button>
        ))}
      </aside>
      <section style={{ display: "grid", gap: 16 }}>
        <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 12 }}>
          <div>
            <h1 style={{ margin: 0 }}>Assets</h1>
            <p style={{ color: "var(--techlit-text-muted)", margin: "4px 0 0" }}>Today</p>
          </div>
          <div style={{ display: "flex", gap: 8 }}>
            <Button variant="ghost">Search</Button>
            <Button variant="ghost">Filter</Button>
            <Button variant="ghost">View</Button>
          </div>
        </div>
        <Badge tone="accent">{bucket}</Badge>
        <MediaGrid>
          {mediaItems.map((item) => (
            <MediaCard aspect={item.kind as "image" | "video" | "audio"} key={item.id} label={item.label} title={item.title} />
          ))}
        </MediaGrid>
      </section>
    </div>
  );
}
