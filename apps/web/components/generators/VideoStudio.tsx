"use client";

import { useEffect, useState } from "react";
import {
  Badge,
  Button,
  ControlPill,
  CostEstimate,
  Dialog,
  Inspector,
  MediaCard,
  MediaGrid,
  ModelPicker,
  Switch,
  Tabs,
  Textarea,
  VideoPlayer
} from "@techlit/ui";
import { OptionPickerDialog } from "@/components/options/OptionPickerDialog";
import { apiFetch, DEV_WORKSPACE_ID } from "@/lib/api";
import { optionLabel } from "@/lib/option-thumbnails";
import { mediaPlaceholder } from "@/lib/placeholders";
import type { Asset } from "@/lib/studio-types";

interface VideoGenerationResponse {
  asset: Asset;
  manifest: Record<string, unknown>;
}

export function VideoStudio() {
  const [tab, setTab] = useState("create");
  const [videos, setVideos] = useState<Asset[]>([]);
  const [images, setImages] = useState<Asset[]>([]);
  const [prompt, setPrompt] = useState("");
  const [model, setModel] = useState("minimax_h3_ref2va");
  const [multiShot, setMultiShot] = useState(false);
  const [selectedVideo, setSelectedVideo] = useState<Asset | null>(null);
  const [selectedImage, setSelectedImage] = useState<Asset | null>(null);
  const [editAction, setEditAction] = useState("trim");
  const [editGoal, setEditGoal] = useState("");
  const [editOpen, setEditOpen] = useState(false);
  const [presetOpen, setPresetOpen] = useState(false);
  const [stylePreset, setStylePreset] = useState("general");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function refresh() {
    try {
      const params = `workspace_id=${DEV_WORKSPACE_ID}&bucket=assets`;
      const [videoData, imageData] = await Promise.all([
        apiFetch<Asset[]>(`/v1/assets?${params}&kind=video`),
        apiFetch<Asset[]>(`/v1/assets?${params}&kind=image`)
      ]);
      setVideos(videoData);
      setImages(imageData);
      if (!selectedVideo && videoData[0]) setSelectedVideo(videoData[0]);
      if (!selectedImage && imageData[0]) setSelectedImage(imageData[0]);
      setError(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load video studio data.");
    }
  }

  async function generate() {
    try {
      const references = [];
      if (tab === "motion") {
        if (selectedVideo && selectedImage) {
          references.push(
            { role: "motion", asset_version_id: selectedVideo.version.id },
            { role: "identity", asset_version_id: selectedImage.version.id }
          );
        }
      } else if (selectedImage) {
        references.push({ role: "identity", asset_version_id: selectedImage.version.id });
      }
      const keyframes =
        model === "minimax_h3_fl2va" && selectedImage
          ? { first_frame_asset_version_id: selectedImage.version.id }
          : {};
      const result = await apiFetch<VideoGenerationResponse>("/v1/video/generations", {
        method: "POST",
        body: JSON.stringify({
          workspace_id: DEV_WORKSPACE_ID,
          model_id: model,
          prompt,
          parameters: {
            width: 1344,
            height: 768,
            fps: 24,
            frame_count: 124,
            style_preset: stylePreset
          },
          references,
          keyframes,
          native_audio: true,
          motion_control:
            tab === "motion" ? { copy_motion: true, copy_camera: true } : {},
          idempotency_key: `video-${crypto.randomUUID()}`
        })
      });
      setNotice(`Video generated: ${result.asset.name}`);
      setSelectedVideo(result.asset);
      setPrompt("");
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Video generation failed.");
    }
  }

  async function editSelected() {
    if (!selectedVideo) return;
    try {
      const result = await apiFetch<VideoGenerationResponse>(
        `/v1/videos/${selectedVideo.id}/edit`,
        {
          method: "POST",
          body: JSON.stringify({
            action: editAction,
            goal: editGoal || `${editAction} operation`,
            model_id: editAction === "extend" ? "minimax_h3_fl2va" : "minimax_h3_ref2va",
            parameters: editAction === "trim" ? { in: 12, out: 100 } : {},
            preserve: ["identity", "blocking", "dialogue", "grade"]
          })
        }
      );
      setEditOpen(false);
      setNotice(`${editAction} committed as ${result.asset.name}`);
      setSelectedVideo(result.asset);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Video edit failed.");
    }
  }

  async function extractAudio() {
    if (!selectedVideo) return;
    try {
      const result = await apiFetch<{ asset: Asset }>(
        `/v1/videos/${selectedVideo.id}/extract-audio`,
        { method: "POST", body: "{}" }
      );
      setNotice(`Audio extracted: ${result.asset.name}`);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Audio extraction failed.");
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  return (
    <div className="techlit-generator-layout">
      <aside className="techlit-generator-rail" aria-label="Video controls">
        <Tabs
          activeId={tab}
          items={[
            { id: "create", label: "Create Video" },
            { id: "edit", label: "Edit Video" },
            { id: "motion", label: "Motion Control" }
          ]}
          label="Video mode"
          onChange={setTab}
        />
        <section className="techlit-card" style={{ display: "grid", gap: 10, padding: 12 }}>
          <strong>{tab === "motion" ? "Motion Control" : "General"}</strong>
          <div style={{ color: "var(--techlit-text-muted)", fontSize: 12 }}>
            {tab === "motion"
              ? "Copy motion/camera behavior from the selected video to the selected image identity."
              : "Compose a sealed Ref2VA shot or exact FL2VA keyframes."}
          </div>
          <label className="techlit-field">
            <span>Identity/first-frame image</span>
            <select
              className="techlit-select"
              onChange={(event) =>
                setSelectedImage(images.find((asset) => asset.id === event.target.value) ?? null)
              }
              value={selectedImage?.id ?? ""}
            >
              {images.map((asset) => (
                <option key={asset.id} value={asset.id}>
                  {asset.name}
                </option>
              ))}
            </select>
          </label>
          {tab === "motion" ? (
            <label className="techlit-field">
              <span>Motion reference video</span>
              <select
                className="techlit-select"
                onChange={(event) =>
                  setSelectedVideo(videos.find((asset) => asset.id === event.target.value) ?? null)
                }
                value={selectedVideo?.id ?? ""}
              >
                {videos.map((asset) => (
                  <option key={asset.id} value={asset.id}>
                    {asset.name}
                  </option>
                ))}
              </select>
            </label>
          ) : null}
          <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between" }}>
            <span>Multi-shot</span>
            <Switch checked={multiShot} label="Multi-shot" onChange={setMultiShot} />
          </div>
        </section>
        <Textarea
          label="Video prompt"
          onChange={setPrompt}
          placeholder='Describe your video, like "A woman walking through a neon-lit city". Add elements using @'
          value={prompt}
        />
        <div style={{ display: "flex", flexWrap: "wrap", gap: 8 }}>
          <ModelPicker modality="video" onChange={setModel} value={model} />
          <ControlPill label="Preset" onClick={() => setPresetOpen(true)} value={optionLabel("style", stylePreset)} />
          <ControlPill label="Duration" value="5s" />
          <ControlPill label="Profile" value="768p" />
          <ControlPill label="Sound" value="On" />
        </div>
        <div style={{ display: "grid", gap: 8 }}>
          <CostEstimate amount="$0.42" />
          <Button disabled={!prompt.trim()} onClick={() => void generate()} variant="primary">
            Generate
          </Button>
          <Button disabled={!selectedVideo || tab !== "edit"} onClick={() => setEditOpen(true)}>
            Edit selected video
          </Button>
        </div>
      </aside>
      <section className="techlit-generator-output" aria-label="Video history">
        {error ? <p role="alert">{error}</p> : null}
        {notice ? <p style={{ color: "var(--techlit-success)" }}>{notice}</p> : null}
        <VideoPlayer title={selectedVideo?.name ?? "Video preview"} />
        <MediaGrid>
          {videos.map((asset) => (
            <MediaCard
              aspect="video"
              imageSrc={mediaPlaceholder("video")}
              key={asset.id}
              label={asset.version.media_metadata.generation ? "Generated" : "Uploaded"}
              title={asset.name}
            >
              <Button onClick={() => setSelectedVideo(asset)} variant="ghost">
                Open
              </Button>
            </MediaCard>
          ))}
          {videos.length === 0 ? (
            <div className="techlit-empty-state">
              <h3>No videos yet</h3>
              <p>Generate a Ref2VA shot or FL2VA keyframe.</p>
            </div>
          ) : null}
        </MediaGrid>
      </section>
      {selectedVideo ? (
        <Inspector
          author="Video Studio"
          details={[
            { label: "Kind", value: selectedVideo.kind },
            { label: "Rights", value: selectedVideo.rights_status },
            { label: "SHA-256", value: selectedVideo.version.sha256.slice(0, 16) },
            { label: "Bytes", value: String(selectedVideo.version.byte_size) }
          ]}
          edit={
            <div className="techlit-menu">
              <button onClick={() => setEditOpen(true)} type="button">
                Edit video
              </button>
              <button onClick={() => void extractAudio()} type="button">
                Extract audio
              </button>
              <a href={`${process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000"}/v1/assets/${selectedVideo.id}/download`}>
                Download
              </a>
            </div>
          }
          onClose={() => setSelectedVideo(null)}
          prompt={String(
            selectedVideo.version.media_metadata.generation
              ? (selectedVideo.version.media_metadata.generation as { prompt?: string }).prompt ??
                  selectedVideo.name
              : selectedVideo.name
          )}
          title={selectedVideo.name}
        />
      ) : null}
      <Dialog onClose={() => setEditOpen(false)} open={editOpen} title="Edit video">
        <div style={{ display: "grid", gap: 12 }}>
          <label className="techlit-field">
            <span>Action</span>
            <select
              className="techlit-select"
              onChange={(event) => setEditAction(event.target.value)}
              value={editAction}
            >
              <option value="trim">Trim</option>
              <option value="reframe">Reframe</option>
              <option value="upscale">Upscale</option>
              <option value="remove_background">Remove Background</option>
              <option value="sdr_to_hdr">SDR to HDR</option>
              <option value="edit_video">Edit video</option>
              <option value="change_scene">Change scene</option>
              <option value="relight">Relight</option>
              <option value="extend">Extend</option>
            </select>
          </label>
          <label className="techlit-field">
            <span>Goal</span>
            <textarea
              className="techlit-textarea"
              onChange={(event) => setEditGoal(event.target.value)}
              placeholder="One narrow change and preservation requirements."
              value={editGoal}
            />
          </label>
          <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
            <Button onClick={() => setEditOpen(false)}>Cancel</Button>
            <Button onClick={() => void editSelected()} variant="primary">
              Commit edit
            </Button>
          </div>
        </div>
      </Dialog>
      <OptionPickerDialog
        category="style"
        onClose={() => setPresetOpen(false)}
        onSelect={setStylePreset}
        open={presetOpen}
        title="Video Style Preset"
        value={stylePreset}
      />
    </div>
  );
}
