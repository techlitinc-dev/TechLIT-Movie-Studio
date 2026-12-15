"use client";

import { useEffect, useRef, useState } from "react";
import { Badge, Button, Dialog, MediaCard, MediaGrid, UploadDropzone } from "@techlit/ui";
import { apiFetch, DEV_WORKSPACE_ID, fileToBase64 } from "@/lib/api";
import { mediaPlaceholder } from "@/lib/placeholders";
import type { Asset } from "@/lib/studio-types";

const bucketLabels = [
  { id: "assets", label: "Assets" },
  { id: "projects", label: "Projects" },
  { id: "favourites", label: "Favourites" },
  { id: "elements", label: "Elements" },
  { id: "trash", label: "Trash" }
] as const;

export function AssetsWorkspace() {
  const [bucket, setBucket] = useState<string>("assets");
  const [assets, setAssets] = useState<Asset[]>([]);
  const [favorites, setFavorites] = useState<Asset[]>([]);
  const [trash, setTrash] = useState<Asset[]>([]);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  async function refresh() {
    try {
      const params = `workspace_id=${DEV_WORKSPACE_ID}`;
      const [all, favoriteData, trashData] = await Promise.all([
        apiFetch<Asset[]>(`/v1/assets?${params}&bucket=assets`),
        apiFetch<Asset[]>(`/v1/assets?${params}&bucket=favorites`),
        apiFetch<Asset[]>(`/v1/assets?${params}&bucket=trash`)
      ]);
      setAssets(all);
      setFavorites(favoriteData);
      setTrash(trashData);
      setError(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load assets.");
    }
  }

  async function uploadFile(file: File) {
    try {
      await apiFetch<Asset>("/v1/assets", {
        method: "POST",
        body: JSON.stringify({
          workspace_id: DEV_WORKSPACE_ID,
          filename: file.name,
          declared_content_type: file.type,
          content_base64: await fileToBase64(file),
          rights_status: "approved"
        })
      });
      setUploadOpen(false);
      setNotice(`${file.name} uploaded.`);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Upload failed.");
    }
  }

  async function assetAction(asset: Asset, action: "favorite" | "trash" | "restore") {
    try {
      await apiFetch(`/v1/assets/${asset.id}/${action}`, { method: "POST", body: "{}" });
      setNotice(`${asset.name}: ${action} complete.`);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Asset action failed.");
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  const displayedAssets =
    bucket === "favorites" ? favorites : bucket === "trash" ? trash : bucket === "assets" ? assets : [];

  return (
    <div className="techlit-assets-layout">
      <aside className="techlit-assets-sidebar" aria-label="Asset buckets">
        <strong style={{ padding: "0 12px" }}>Assets</strong>
        {bucketLabels.map((item) => {
          const count =
            item.id === "assets"
              ? assets.length
              : item.id === "favourites"
                ? favorites.length
                : item.id === "trash"
                  ? trash.length
                  : item.id === "elements"
                    ? 0
                    : 0;
          return (
            <button
              aria-current={bucket === item.id ? "page" : undefined}
              key={item.id}
              onClick={() => setBucket(item.id)}
              type="button"
            >
              <span>{item.label}</span>
              <span>{count}</span>
            </button>
          );
        })}
        <div
          style={{
            color: "var(--techlit-text-subtle)",
            fontSize: 12,
            fontWeight: 800,
            padding: "12px 12px 4px",
            textTransform: "uppercase"
          }}
        >
          Tools
        </div>
        {["Images", "Video", "Audio", "Enhanced"].map((label) => (
          <button key={label} onClick={() => setBucket(label.toLowerCase())} type="button">
            <span>{label}</span>
            <span>{assets.filter((asset) => asset.kind === label.toLowerCase()).length}</span>
          </button>
        ))}
      </aside>
      <section style={{ display: "grid", gap: 16 }}>
        <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 12 }}>
          <div>
            <h1 style={{ margin: 0 }}>Assets</h1>
            <p style={{ color: "var(--techlit-text-muted)", margin: "4px 0 0" }}>
              Validated uploads, favorites, trash, and rights state.
            </p>
          </div>
          <div style={{ display: "flex", gap: 8 }}>
            <Button onClick={() => setUploadOpen(true)} variant="primary">
              Upload
            </Button>
            <Button variant="ghost">Filter</Button>
            <Button variant="ghost">View</Button>
          </div>
        </div>
        {error ? <p role="alert">{error}</p> : null}
        {notice ? <p style={{ color: "var(--techlit-success)" }}>{notice}</p> : null}
        <Badge tone="accent">{bucket}</Badge>
        <MediaGrid>
          {displayedAssets.map((asset) => (
            <MediaCard
              aspect={asset.kind as "image" | "video" | "audio"}
              imageSrc={mediaPlaceholder(asset.kind)}
              key={asset.id}
              label={`${asset.kind} · ${asset.rights_status}`}
              title={asset.name}
            >
              {bucket === "trash" ? (
                <Button onClick={() => void assetAction(asset, "restore")} variant="ghost">
                  Restore
                </Button>
              ) : (
                <>
                  <Button onClick={() => void assetAction(asset, "favorite")} variant="ghost">
                    {asset.favorite ? "★" : "☆"}
                  </Button>
                  <Button onClick={() => void assetAction(asset, "trash")} variant="ghost">
                    Trash
                  </Button>
                </>
              )}
            </MediaCard>
          ))}
        </MediaGrid>
        {displayedAssets.length === 0 ? (
          <div className="techlit-empty-state">
            <h3>No assets</h3>
            <p>Upload media or switch buckets.</p>
          </div>
        ) : null}
      </section>
      <Dialog onClose={() => setUploadOpen(false)} open={uploadOpen} title="Upload asset">
        <div style={{ display: "grid", gap: 16 }}>
          <UploadDropzone
            description="MIME type and checksum are verified before the AssetVersion is committed."
            label="Choose media"
            onUpload={() => fileInputRef.current?.click()}
          />
          <input
            aria-label="Asset file"
            hidden
            onChange={(event) => {
              const file = event.target.files?.[0];
              if (file) void uploadFile(file);
            }}
            ref={fileInputRef}
            type="file"
          />
        </div>
      </Dialog>
    </div>
  );
}
