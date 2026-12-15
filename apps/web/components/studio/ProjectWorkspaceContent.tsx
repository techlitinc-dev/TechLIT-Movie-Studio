"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import {
  Badge,
  Button,
  Dialog,
  EmptyState,
  Inspector,
  MediaCard,
  MediaGrid,
  ProcessingCard,
  UploadDropzone
} from "@techlit/ui";
import { apiFetch, DEV_WORKSPACE_ID, fileToBase64 } from "@/lib/api";
import { mediaPlaceholder } from "@/lib/placeholders";
import type { Asset, ElementRecord, Project } from "@/lib/studio-types";

interface ProjectWorkspaceContentProps {
  slug: string;
}

export function ProjectWorkspaceContent({ slug }: ProjectWorkspaceContentProps) {
  const [project, setProject] = useState<Project | null>(null);
  const [assets, setAssets] = useState<Asset[]>([]);
  const [elements, setElements] = useState<ElementRecord[]>([]);
  const [selectedAsset, setSelectedAsset] = useState<Asset | null>(null);
  const [uploadOpen, setUploadOpen] = useState(false);
  const [elementOpen, setElementOpen] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [elementForm, setElementForm] = useState({
    category: "character",
    name: "",
    descriptor: "",
    state: "clean"
  });
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  async function refresh() {
    try {
      const found = await apiFetch<Project>(
        `/v1/projects/by-slug/${slug}?workspace_id=${DEV_WORKSPACE_ID}`
      );
      setProject(found);
      const [assetData, elementData] = await Promise.all([
        apiFetch<Asset[]>(
          `/v1/assets?workspace_id=${DEV_WORKSPACE_ID}&project_id=${found.id}&bucket=assets`
        ),
        apiFetch<ElementRecord[]>(
          `/v1/elements?workspace_id=${DEV_WORKSPACE_ID}&project_id=${found.id}`
        )
      ]);
      setAssets(assetData);
      setElements(elementData);
      setError(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load project workspace.");
    }
  }

  async function uploadFile(file: File) {
    if (!project) return;
    try {
      await apiFetch<Asset>("/v1/assets", {
        method: "POST",
        body: JSON.stringify({
          workspace_id: DEV_WORKSPACE_ID,
          project_id: project.id,
          filename: file.name,
          declared_content_type: file.type,
          content_base64: await fileToBase64(file),
          rights_status: "approved"
        })
      });
      setUploadOpen(false);
      setNotice(`${file.name} uploaded and checksummed.`);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Upload failed.");
    }
  }

  async function createElement() {
    if (!project || !selectedAsset) return;
    try {
      await apiFetch(`/v1/assets/${selectedAsset.id}/create-element`, {
        method: "POST",
        body: JSON.stringify({
          workspace_id: DEV_WORKSPACE_ID,
          project_id: project.id,
          category: elementForm.category,
          name: elementForm.name,
          descriptor: elementForm.descriptor,
          state: elementForm.state
        })
      });
      setElementOpen(false);
      setNotice(`Element ${elementForm.name} created from ${selectedAsset.name}.`);
      setElementForm({ category: "character", name: "", descriptor: "", state: "clean" });
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to create Element.");
    }
  }

  async function assetAction(asset: Asset, action: "favorite" | "trash") {
    try {
      await apiFetch(`/v1/assets/${asset.id}/${action}`, { method: "POST", body: "{}" });
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Asset action failed.");
    }
  }

  async function validateReference(asset: Asset) {
    try {
      const result = await apiFetch<{ status: string }>("/v1/references/validate", {
        method: "POST",
        body: JSON.stringify({ asset_version_ids: [asset.version.id] })
      });
      setNotice(`Reference approved for ${asset.name}: ${result.status}.`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Reference validation failed.");
    }
  }

  async function shareAsset(asset: Asset, scope: "review" | "publish") {
    try {
      const result = await apiFetch<{ public_url: string }>("/v1/asset-shares", {
        method: "POST",
        body: JSON.stringify({ asset_id: asset.id, scope })
      });
      setNotice(`${scope === "publish" ? "Published" : "Shared"} ${asset.name}: ${result.public_url}`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Share failed.");
    }
  }

  useEffect(() => {
    void refresh();
  }, [slug]);

  if (error && !project) {
    return <EmptyState description={error} title="Project unavailable" />;
  }

  return (
    <div style={{ display: "grid", gap: 16 }}>
      <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between", gap: 12 }}>
        <div>
          <h1 style={{ margin: 0 }}>{project?.title ?? slug}</h1>
          <p style={{ color: "var(--techlit-text-muted)", margin: "4px 0 0" }}>
            {assets.length} asset(s) · {elements.length} Element(s) · Local execution
          </p>
        </div>
        <div style={{ display: "flex", gap: 8 }}>
          <Badge tone="success">Private project</Badge>
          <Button onClick={() => setUploadOpen(true)} variant="primary">
            Upload
          </Button>
        </div>
      </div>
      {error ? <p role="alert">{error}</p> : null}
      {notice ? <p style={{ color: "var(--techlit-success)" }}>{notice}</p> : null}
      <MediaGrid>
        {assets.map((asset) => (
          <MediaCard
            aspect={asset.kind as "image" | "video" | "audio"}
            imageSrc={mediaPlaceholder(asset.kind)}
            key={asset.id}
            label={`${asset.kind} · ${asset.rights_status}`}
            title={asset.name}
          >
            <Button onClick={() => setSelectedAsset(asset)} variant="ghost">
              Open
            </Button>
            <Button onClick={() => void assetAction(asset, "favorite")} variant="ghost">
              {asset.favorite ? "★" : "☆"}
            </Button>
            <Button onClick={() => void assetAction(asset, "trash")} variant="ghost">
              Trash
            </Button>
          </MediaCard>
        ))}
        {assets.length === 0 ? (
          <ProcessingCard description="Upload an approved image, video, or audio reference." title="No assets yet" />
        ) : null}
      </MediaGrid>
      <EmptyState
        action={
          <div style={{ display: "flex", flexWrap: "wrap", gap: 8, justifyContent: "center" }}>
            {elements.slice(0, 4).map((element) => (
              <Badge key={element.id}>{element.handle}</Badge>
            ))}
            <Link className="techlit-badge techlit-badge--accent" href={`/p/${slug}/elements`}>
              Manage Elements
            </Link>
          </div>
        }
        description="Create an approved character, location, or prop Element from an uploaded reference."
        title="Build the project Canvas"
      />
      {selectedAsset ? (
        <Inspector
          author="Project asset"
          details={[
            { label: "Kind", value: selectedAsset.kind },
            { label: "Rights", value: selectedAsset.rights_status },
            { label: "Review", value: selectedAsset.review_status },
            { label: "SHA-256", value: selectedAsset.version.sha256.slice(0, 16) },
            { label: "Bytes", value: String(selectedAsset.version.byte_size) }
          ]}
          edit={
            <div className="techlit-menu">
              <button
                onClick={() => {
                  setElementOpen(true);
                }}
                type="button"
              >
                Create element
              </button>
              <button onClick={() => void validateReference(selectedAsset)} type="button">
                Validate @ reference
              </button>
              <button onClick={() => void shareAsset(selectedAsset, "review")} type="button">
                Create review share
              </button>
              <button onClick={() => void shareAsset(selectedAsset, "publish")} type="button">
                Publish approved asset
              </button>
              <button onClick={() => void assetAction(selectedAsset, "trash")} type="button">
                Move to trash
              </button>
            </div>
          }
          onClose={() => setSelectedAsset(null)}
          prompt={selectedAsset.version.media_metadata.detected_content_type as string}
          title={selectedAsset.name}
        />
      ) : null}
      <Dialog onClose={() => setUploadOpen(false)} open={uploadOpen} title="Upload project asset">
        <div style={{ display: "grid", gap: 16 }}>
          <UploadDropzone
            description="PNG, JPEG, WebP, MP4, WAV, or MP3. MIME type and checksum are validated."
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
      <Dialog onClose={() => setElementOpen(false)} open={elementOpen} title="Create Element">
        <div style={{ display: "grid", gap: 16 }}>
          <label className="techlit-field">
            <span>Category</span>
            <select
              className="techlit-select"
              onChange={(event) =>
                setElementForm((form) => ({ ...form, category: event.target.value }))
              }
              value={elementForm.category}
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
              onChange={(event) => setElementForm((form) => ({ ...form, name: event.target.value }))}
              placeholder="Maya Larkin"
              value={elementForm.name}
            />
          </label>
          <label className="techlit-field">
            <span>Descriptor</span>
            <textarea
              className="techlit-textarea"
              onChange={(event) =>
                setElementForm((form) => ({ ...form, descriptor: event.target.value }))
              }
              placeholder="Age, build, posture, wardrobe, marks, state."
              value={elementForm.descriptor}
            />
          </label>
          <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
            <Button onClick={() => setElementOpen(false)}>Cancel</Button>
            <Button
              disabled={elementForm.name.trim().length === 0}
              onClick={() => void createElement()}
              variant="primary"
            >
              Create
            </Button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
