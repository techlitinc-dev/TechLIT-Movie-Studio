"use client";

import { useState } from "react";
import {
  AudioWaveform,
  Button,
  ControlPill,
  CostEstimate,
  MediaCard,
  MediaGrid,
  Slider,
  Stepper,
  Tabs,
  Textarea,
  UploadDropzone
} from "@techlit/ui";
import { mediaItems } from "@/lib/studio-mock";

export function AudioStudio() {
  const [tab, setTab] = useState("dialogue");
  const [script, setScript] = useState("");
  const [voiceDetails, setVoiceDetails] = useState("");
  const [speed, setSpeed] = useState(50);
  const [pitch, setPitch] = useState(50);
  const [volume, setVolume] = useState(70);
  const [batch, setBatch] = useState(1);

  return (
    <div className="techlit-generator-layout">
      <aside className="techlit-generator-rail" aria-label="Audio controls">
        <Tabs
          activeId={tab}
          items={[
            { id: "dialogue", label: "Dialogue" },
            { id: "voice", label: "Voice Reference" },
            { id: "localization", label: "Localization" }
          ]}
          label="Audio mode"
          onChange={setTab}
        />
        <UploadDropzone description="Up to 3 authorized voices/audios or images" label="Upload media" />
        <Textarea
          label="Script"
          maxLength={4000}
          onChange={setScript}
          placeholder="Write exactly what the voice will read out loud. Type @ to reference attachments."
          value={script}
        />
        <div style={{ display: "grid", gap: 8 }}>
          <ControlPill label="Route" value="H3 Ref2VA native audio" />
          <Stepper label="Batch size" max={4} min={1} onChange={setBatch} value={batch} />
        </div>
        <Textarea
          label="Voice details"
          maxLength={500}
          onChange={setVoiceDetails}
          placeholder="Warm, friendly female voice, calm and happy."
          value={voiceDetails}
        />
        <section className="techlit-card" style={{ display: "grid", gap: 12, padding: 12 }}>
          <strong>Advanced settings</strong>
          <Slider label="Speed" onChange={setSpeed} value={speed} />
          <Slider label="Pitch" onChange={setPitch} value={pitch} />
          <Slider label="Volume" onChange={setVolume} value={volume} />
        </section>
        <div style={{ display: "grid", gap: 8 }}>
          <CostEstimate amount={`$${(0.42 * batch).toFixed(2)}`} />
          <Button variant="primary">Generate</Button>
        </div>
      </aside>
      <section className="techlit-generator-output" aria-label="Audio history">
        <Tabs
          activeId="history"
          items={[
            { id: "history", label: "History" },
            { id: "how", label: "How it works" }
          ]}
          label="Audio output information"
          onChange={() => undefined}
        />
        <section className="techlit-card" style={{ display: "grid", gap: 10, padding: 14 }}>
          <div style={{ alignItems: "center", display: "flex", gap: 12 }}>
            <Button aria-label="Play audio" variant="ghost">
              ▶
            </Button>
            <div style={{ flex: 1 }}>
              <AudioWaveform />
            </div>
            <span style={{ color: "var(--techlit-text-muted)" }}>00:06</span>
          </div>
          <strong>Driftline voice reference test</strong>
          <span style={{ color: "var(--techlit-text-muted)" }}>
            Extracted from an approved Ref2VA dialogue test.
          </span>
        </section>
        <MediaGrid>
          {mediaItems.filter((item) => item.kind === "audio").map((item) => (
            <MediaCard aspect="audio" key={item.id} label={item.label} title={item.title} />
          ))}
        </MediaGrid>
      </section>
    </div>
  );
}
