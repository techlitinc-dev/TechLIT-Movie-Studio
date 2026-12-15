"use client";

import { useEffect, useState } from "react";
import {
  AudioWaveform,
  Button,
  ControlPill,
  CostEstimate,
  Inspector,
  MediaCard,
  MediaGrid,
  Tabs,
  Textarea
} from "@techlit/ui";
import { apiFetch, DEV_WORKSPACE_ID } from "@/lib/api";
import { mediaPlaceholder } from "@/lib/placeholders";
import type { Asset } from "@/lib/studio-types";

export function AudioStudio() {
  const [tab, setTab] = useState("dialogue");
  const [videos, setVideos] = useState<Asset[]>([]);
  const [audios, setAudios] = useState<Asset[]>([]);
  const [selectedVideo, setSelectedVideo] = useState<Asset | null>(null);
  const [selectedAudio, setSelectedAudio] = useState<Asset | null>(null);
  const [script, setScript] = useState("Stay quiet.");
  const [targetLanguage, setTargetLanguage] = useState("es-ES");
  const [translatedScript, setTranslatedScript] = useState("Permanece en silencio.");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function refresh() {
    try {
      const params = `workspace_id=${DEV_WORKSPACE_ID}&bucket=assets`;
      const [videoData, audioData] = await Promise.all([
        apiFetch<Asset[]>(`/v1/assets?${params}&kind=video`),
        apiFetch<Asset[]>(`/v1/assets?${params}&kind=audio`)
      ]);
      setVideos(videoData);
      setAudios(audioData);
      if (!selectedVideo && videoData[0]) setSelectedVideo(videoData[0]);
      if (!selectedAudio && audioData[0]) setSelectedAudio(audioData[0]);
      setError(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load audio workspace.");
    }
  }

  async function extractAudio() {
    if (!selectedVideo) return;
    try {
      const result = await apiFetch<{ asset: Asset }>(
        `/v1/videos/${selectedVideo.id}/extract-audio`,
        { method: "POST", body: "{}" }
      );
      setNotice(`WAV derivative created: ${result.asset.name}`);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Audio extraction failed.");
    }
  }

  async function localize() {
    if (!selectedVideo) return;
    try {
      const voiceIds = selectedAudio ? [selectedAudio.version.id] : [];
      const result = await apiFetch<{ asset: Asset }>(
        `/v1/videos/${selectedVideo.id}/localize`,
        {
          method: "POST",
          body: JSON.stringify({
            workspace_id: DEV_WORKSPACE_ID,
            source_asset_id: selectedVideo.id,
            target_language: targetLanguage,
            translated_script: translatedScript,
            voice_reference_asset_version_ids: voiceIds
          })
        }
      );
      setNotice(`Localized video created: ${result.asset.name}`);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Localization failed.");
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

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
        <section className="techlit-card" style={{ display: "grid", gap: 10, padding: 12 }}>
          <strong>Source video</strong>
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
          <strong>Voice/audio reference</strong>
          <select
            className="techlit-select"
            onChange={(event) =>
              setSelectedAudio(audios.find((asset) => asset.id === event.target.value) ?? null)
            }
            value={selectedAudio?.id ?? ""}
          >
            {audios.map((asset) => (
              <option key={asset.id} value={asset.id}>
                {asset.name}
              </option>
            ))}
          </select>
        </section>
        <Textarea
          label="Exact script"
          onChange={setScript}
          placeholder="Write exactly what the voice will read out loud."
          value={script}
        />
        <div style={{ display: "grid", gap: 8 }}>
          <ControlPill label="Route" value="H3 Ref2VA native audio" />
          <ControlPill label="Fixed voice" value="Paste verbatim in prompt" />
        </div>
        <Textarea
          label="Voice details"
          onChange={() => undefined}
          placeholder="Warm, controlled, quiet under pressure."
          value="Warm, controlled, quiet under pressure."
        />
        {tab === "localization" ? (
          <section className="techlit-card" style={{ display: "grid", gap: 10, padding: 12 }}>
            <label className="techlit-field">
              <span>Target language</span>
              <input
                className="techlit-input"
                onChange={(event) => setTargetLanguage(event.target.value)}
                value={targetLanguage}
              />
            </label>
            <label className="techlit-field">
              <span>Approved translated script</span>
              <textarea
                className="techlit-textarea"
                onChange={(event) => setTranslatedScript(event.target.value)}
                value={translatedScript}
              />
            </label>
          </section>
        ) : null}
        <div style={{ display: "grid", gap: 8 }}>
          <CostEstimate amount="$0.42" />
          <Button onClick={() => void extractAudio()}>Extract WAV</Button>
          <Button disabled={!selectedVideo} onClick={() => void localize()} variant="primary">
            Generate localized audio-video
          </Button>
        </div>
      </aside>
      <section className="techlit-generator-output" aria-label="Audio history">
        {error ? <p role="alert">{error}</p> : null}
        {notice ? <p style={{ color: "var(--techlit-success)" }}>{notice}</p> : null}
        <section className="techlit-card" style={{ display: "grid", gap: 10, padding: 14 }}>
          <div style={{ alignItems: "center", display: "flex", gap: 12 }}>
            <Button aria-label="Play audio" variant="ghost">
              ▶
            </Button>
            <div style={{ flex: 1 }}>
              <AudioWaveform seed={script.length} />
            </div>
            <span style={{ color: "var(--techlit-text-muted)" }}>00:06</span>
          </div>
          <strong>{selectedAudio?.name ?? "No audio derivative selected"}</strong>
          <span style={{ color: "var(--techlit-text-muted)" }}>
            Exact script: {script || "No script"}
          </span>
        </section>
        <MediaGrid>
          {audios.map((asset) => (
            <MediaCard
              aspect="audio"
              imageSrc={mediaPlaceholder("audio")}
              key={asset.id}
              label="WAV"
              title={asset.name}
            >
              <Button onClick={() => setSelectedAudio(asset)} variant="ghost">
                Open
              </Button>
            </MediaCard>
          ))}
          {videos.map((asset) => (
            <MediaCard
              aspect="video"
              imageSrc={mediaPlaceholder("video")}
              key={asset.id}
              label="Video"
              title={asset.name}
            >
              <Button onClick={() => setSelectedVideo(asset)} variant="ghost">
                Use
              </Button>
            </MediaCard>
          ))}
        </MediaGrid>
      </section>
      {selectedAudio ? (
        <Inspector
          author="Audio Studio"
          details={[
            { label: "Kind", value: selectedAudio.kind },
            { label: "Content type", value: selectedAudio.version.content_type },
            { label: "SHA-256", value: selectedAudio.version.sha256.slice(0, 16) },
            { label: "Bytes", value: String(selectedAudio.version.byte_size) }
          ]}
          onClose={() => setSelectedAudio(null)}
          prompt={String(
            selectedAudio.version.media_metadata.generation
              ? (selectedAudio.version.media_metadata.generation as { task?: string }).task ?? "audio"
              : "audio"
          )}
          title={selectedAudio.name}
        />
      ) : null}
    </div>
  );
}
