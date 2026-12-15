"use client";

import { useState } from "react";
import {
  Button,
  ControlPill,
  CostEstimate,
  Dialog,
  EmptyState,
  MediaCard,
  MediaGrid,
  ModelPicker,
  ProcessingCard,
  Stepper,
  Switch,
  Tabs,
  Textarea,
  UploadDropzone,
  VideoPlayer
} from "@techlit/ui";
import { mediaItems } from "@/lib/studio-mock";

export function VideoStudio() {
  const [tab, setTab] = useState("create");
  const [prompt, setPrompt] = useState("");
  const [model, setModel] = useState("minimax_h3_ref2va");
  const [multiShot, setMultiShot] = useState(false);
  const [framePickerOpen, setFramePickerOpen] = useState(false);
  const [batch, setBatch] = useState(1);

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
          <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between" }}>
            <div>
              <strong>General</strong>
              <div style={{ color: "var(--techlit-text-muted)", fontSize: 12 }}>CINEDANCE preset</div>
            </div>
            <Button onClick={() => setFramePickerOpen(true)} variant="ghost">
                Change
            </Button>
          </div>
          <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: 8 }}>
            <button className="techlit-upload-dropzone" onClick={() => setFramePickerOpen(true)} style={{ minHeight: 96 }} type="button">
              Start frame
            </button>
            <button className="techlit-upload-dropzone" onClick={() => setFramePickerOpen(true)} style={{ minHeight: 96 }} type="button">
              End frame
            </button>
          </div>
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
          <ControlPill label="Enhance" value="On" />
          <ControlPill label="Sound" value="On" />
          <ControlPill label="Duration" value="5s" />
          <ControlPill label="Profile" value="768p" />
          <ModelPicker modality="video" onChange={setModel} value={model} />
          <Stepper label="Candidate count" max={4} min={1} onChange={setBatch} value={batch} />
        </div>
        <div style={{ display: "grid", gap: 8 }}>
          <CostEstimate amount={`$${(0.42 * batch).toFixed(2)}`} />
          <Button variant="primary">Generate</Button>
        </div>
      </aside>
      <section className="techlit-generator-output" aria-label="Video history">
        <Tabs
          activeId="history"
          items={[
            { id: "history", label: "History" },
            { id: "how", label: "How it works" }
          ]}
          label="Video output information"
          onChange={() => undefined}
        />
        <VideoPlayer title="Ref2VA result player" />
        <ProcessingCard description="A Ref2VA candidate is waiting for explicit cloud mode." title="Waiting for cloud" />
        <MediaGrid>
          {mediaItems.filter((item) => item.kind === "video").map((item) => (
            <MediaCard aspect="video" key={item.id} label={item.label} title={item.title} />
          ))}
        </MediaGrid>
        <EmptyState description="Upload an image or paste a frame from another generation." title="Make videos in one click" />
      </section>
      <Dialog onClose={() => setFramePickerOpen(false)} open={framePickerOpen} title="Choose frame">
        <div style={{ display: "grid", gap: 16 }}>
          <UploadDropzone description="Upload a first or last frame" label="Upload file" />
          <MediaGrid>
            {mediaItems.filter((item) => item.kind === "image").map((item) => (
              <MediaCard aspect="image" key={item.id} label={item.label} title={item.title} />
            ))}
          </MediaGrid>
        </div>
      </Dialog>
    </div>
  );
}
