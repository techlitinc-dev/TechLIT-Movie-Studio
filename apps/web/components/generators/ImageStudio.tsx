"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import {
  Badge,
  Button,
  Composer,
  ControlPill,
  CostEstimate,
  Dialog,
  Inspector,
  MediaCard,
  MediaGrid,
  ModelPicker,
  OptionCard,
  Stepper
} from "@techlit/ui";
import { OptionPickerDialog } from "@/components/options/OptionPickerDialog";
import { apiFetch, DEV_WORKSPACE_ID } from "@/lib/api";
import { optionImage, optionLabel } from "@/lib/option-thumbnails";
import { mediaPlaceholder } from "@/lib/placeholders";
import type { Asset, Project } from "@/lib/studio-types";

const castFieldLabels = [
  ["budget_in_millions", "Budget in millions"],
  ["archetype", "Archetype"],
  ["identity", "Identity"],
  ["physical_appearance", "Physical Appearance"],
  ["details", "Details"],
  ["outfit", "Outfit"]
] as const;

const castDefaults: Record<(typeof castFieldLabels)[number][0] | "genre" | "era", string> = {
  genre: "noir",
  budget_in_millions: "12",
  era: "modern",
  archetype: "Reluctant investigator",
  identity: "Maya Larkin",
  physical_appearance: "Late twenties, athletic build, short dark hair.",
  details: "Cracks knuckles when sizing up a situation.",
  outfit: "White t-shirt, black trousers, worn trainers."
};

interface ImageGenerationResponse {
  asset: Asset;
  manifest: Record<string, unknown>;
  element?: Record<string, unknown> | null;
}

export function ImageStudio() {
  const [assets, setAssets] = useState<Asset[]>([]);
  const [prompt, setPrompt] = useState("");
  const [model, setModel] = useState("minimax_h3_image");
  const [quality, setQuality] = useState("High");
  const [size, setSize] = useState("2048x2048");
  const [batch, setBatch] = useState(1);
  const [selectedAsset, setSelectedAsset] = useState<Asset | null>(null);
  const [referencesOpen, setReferencesOpen] = useState(false);
  const [castOpen, setCastOpen] = useState(false);
  const [castPicker, setCastPicker] = useState<"genre" | "era" | null>(null);
  const [locationOpen, setLocationOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [castFields, setCastFields] = useState(castDefaults);
  const [locationForm, setLocationForm] = useState({
    prompt: "Empty boardwalk cafe at dawn, quiet ocean light.",
    dominant: "#b9c8bd",
    secondary: "#4c5a50",
    angle: "three-quarter wide",
    height: "eye level"
  });
  const [locationPicker, setLocationPicker] = useState<"camera_setup" | "lighting" | null>(null);
  const [locationCamera, setLocationCamera] = useState("modern_digital");
  const [locationLighting, setLocationLighting] = useState("window_light");
  const [editGoal, setEditGoal] = useState("");
  const [referenceIds, setReferenceIds] = useState<string[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  async function refresh() {
    try {
      const data = await apiFetch<Asset[]>(
        `/v1/assets?workspace_id=${DEV_WORKSPACE_ID}&kind=image&bucket=assets`
      );
      setAssets(data);
      if (!selectedAsset && data[0]) setSelectedAsset(data[0]);
      setError(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load image assets.");
    }
  }

  async function generate() {
    try {
      const result = await apiFetch<ImageGenerationResponse>("/v1/image/generations", {
        method: "POST",
        body: JSON.stringify({
          workspace_id: DEV_WORKSPACE_ID,
          model_id: model,
          prompt,
          parameters: { quality, size },
          references: referenceIds,
          idempotency_key: `image-${crypto.randomUUID()}`
        })
      });
      setNotice(`Image generated: ${result.asset.name}`);
      setSelectedAsset(result.asset);
      setPrompt("");
      setReferenceIds([]);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Image generation failed.");
    }
  }

  async function ensureProjectId() {
    const projects = await apiFetch<Project[]>(`/v1/projects?workspace_id=${DEV_WORKSPACE_ID}`);
    if (projects[0]) return projects[0].id;
    const created = await apiFetch<Project>("/v1/projects", {
      method: "POST",
      body: JSON.stringify({ workspace_id: DEV_WORKSPACE_ID, title: "Image Studio Assets" })
    });
    return created.id;
  }

  async function generateCast() {
    try {
      const projectId = await ensureProjectId();
      const result = await apiFetch<ImageGenerationResponse>("/v1/cast-builders/generate", {
        method: "POST",
        body: JSON.stringify({
          workspace_id: DEV_WORKSPACE_ID,
          project_id: projectId,
          model_id: "minimax_h3_image",
          fields: {
            ...castFields,
            budget_in_millions: Number(castFields.budget_in_millions)
          },
          create_element: true,
          idempotency_key: `cast-${crypto.randomUUID()}`
        })
      });
      setCastOpen(false);
      setNotice(`Cast sheet generated${result.element ? ` and Element ${String(result.element.handle)} created` : ""}.`);
      setSelectedAsset(result.asset);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Cast Builder failed.");
    }
  }

  async function generateLocation() {
    try {
      const projectId = await ensureProjectId();
      const result = await apiFetch<ImageGenerationResponse>("/v1/location-builders/generate", {
        method: "POST",
        body: JSON.stringify({
          workspace_id: DEV_WORKSPACE_ID,
          project_id: projectId,
          model_id: "minimax_h3_image",
          prompt: locationForm.prompt,
          color_transfer: {
            palette: {
              dominant: locationForm.dominant,
              secondary: locationForm.secondary
            }
          },
          camera: {
            setup: optionLabel("camera_setup", locationCamera),
            lighting: optionLabel("lighting", locationLighting),
            angle: locationForm.angle,
            height: locationForm.height
          },
          parameters: { size: "2048x1152" },
          idempotency_key: `location-${crypto.randomUUID()}`
        })
      });
      setLocationOpen(false);
      setNotice(`Location plate generated: ${result.asset.name}`);
      setSelectedAsset(result.asset);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Location Builder failed.");
    }
  }

  async function editSelected() {
    if (!selectedAsset) return;
    try {
      const result = await apiFetch<ImageGenerationResponse>(
        `/v1/images/${selectedAsset.id}/edit`,
        {
          method: "POST",
          body: JSON.stringify({
            model_id: "gpt_image",
            goal: editGoal,
            preserve: ["identity", "camera", "lighting", "grade"],
            parameters: { quality: "high" }
          })
        }
      );
      setEditOpen(false);
      setEditGoal("");
      setNotice(`Edit committed as ${result.asset.name}`);
      setSelectedAsset(result.asset);
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Image edit failed.");
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  const referenceTray = referenceIds
    .map((id) => assets.find((asset) => asset.version.id === id))
    .filter((asset): asset is Asset => Boolean(asset))
    .map((asset) => ({ id: asset.version.id, label: asset.name }));

  return (
    <div className="techlit-image-canvas">
      <div className="techlit-image-canvas__toolbar">
        <Button onClick={() => setCastOpen(true)} variant="ghost">
          Cast Builder
        </Button>
        <Button onClick={() => setLocationOpen(true)} variant="ghost">
          Location Builder
        </Button>
        <Button onClick={() => setReferencesOpen(true)} variant="ghost">
          References
        </Button>
        <Button variant="ghost">Filter</Button>
        <Button variant="ghost">View</Button>
      </div>
      <div className="techlit-image-canvas__feed">
        {error ? <p role="alert">{error}</p> : null}
        {notice ? <p style={{ color: "var(--techlit-success)" }}>{notice}</p> : null}
        <MediaGrid>
          {assets.map((asset) => (
            <MediaCard
              aspect="image"
              imageSrc={mediaPlaceholder("image")}
              key={asset.id}
              label={asset.version.media_metadata.generation ? "Generated" : "Uploaded"}
              title={asset.name}
            >
              <Button onClick={() => setSelectedAsset(asset)} variant="ghost">
                Open
              </Button>
              <Button
                onClick={() =>
                  setReferenceIds((current) =>
                    current.includes(asset.version.id)
                      ? current.filter((id) => id !== asset.version.id)
                      : [...current, asset.version.id]
                  )
                }
                variant="ghost"
              >
                Ref
              </Button>
            </MediaCard>
          ))}
          {assets.length === 0 ? (
            <div className="techlit-empty-state">
              <h3>No images yet</h3>
              <p>Generate an image or open Cast Builder.</p>
            </div>
          ) : null}
        </MediaGrid>
      </div>
      <div className="techlit-image-canvas__composer">
        <Composer
          controls={
            <>
              <ModelPicker modality="image" onChange={setModel} value={model} />
              <ControlPill label="Aspect" value="16:9" />
              <button
                className="techlit-control-pill"
                onClick={() => setQuality(quality === "High" ? "Draft" : "High")}
                type="button"
              >
                <span aria-hidden="true">◇</span>
                <span>
                  Quality: <strong>{quality}</strong>
                </span>
              </button>
              <button
                className="techlit-control-pill"
                onClick={() => setSize(size === "2048x2048" ? "2048x1152" : "2048x2048")}
                type="button"
              >
                <span aria-hidden="true">◆</span>
                <span>
                  Size: <strong>{size}</strong>
                </span>
              </button>
              <Stepper label="Candidate count" max={4} min={1} onChange={setBatch} value={batch} />
            </>
          }
          estimate={<CostEstimate amount={`$${(0.08 * batch).toFixed(2)}`} />}
          onAddElement={() => undefined}
          onAddReference={() => setReferencesOpen(true)}
          onChange={setPrompt}
          onSubmit={() => void generate()}
          placeholder="Describe the scene you imagine"
          promptLabel="Image direction"
          references={referenceTray}
          submitLabel="Generate"
          value={prompt}
        />
      </div>
      {selectedAsset ? (
        <Inspector
          author="Image Studio"
          details={[
            { label: "Kind", value: selectedAsset.kind },
            { label: "Rights", value: selectedAsset.rights_status },
            { label: "SHA-256", value: selectedAsset.version.sha256.slice(0, 16) },
            {
              label: "Task",
              value: String(
                selectedAsset.version.media_metadata.generation
                  ? (selectedAsset.version.media_metadata.generation as { task?: string }).task ?? "upload"
                  : "upload"
              )
            },
            { label: "Bytes", value: String(selectedAsset.version.byte_size) }
          ]}
          edit={
            <div className="techlit-menu">
              <button
                onClick={() => {
                  setEditGoal("Make one narrow targeted change while preserving everything else.");
                  setEditOpen(true);
                }}
                type="button"
              >
                Edit image
              </button>
              <Link href={`/video?startFrame=${selectedAsset.version.id}`}>Turn to video</Link>
              <a href={`${process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000"}/v1/assets/${selectedAsset.id}/download`}>
                Download
              </a>
            </div>
          }
          onClose={() => setSelectedAsset(null)}
          prompt={String(
            selectedAsset.version.media_metadata.generation
              ? (selectedAsset.version.media_metadata.generation as { prompt?: string }).prompt ??
                  selectedAsset.name
              : selectedAsset.name
          )}
          title={selectedAsset.name}
        />
      ) : null}
      <Dialog onClose={() => setReferencesOpen(false)} open={referencesOpen} title="References">
        <div style={{ display: "grid", gap: 12 }}>
          <p style={{ color: "var(--techlit-text-muted)", margin: 0 }}>
            Select approved image Asset versions as ordered references.
          </p>
          <MediaGrid>
            {assets.map((asset) => (
              <button
                aria-pressed={referenceIds.includes(asset.version.id)}
                className="techlit-media-card"
                key={asset.version.id}
                onClick={() =>
                  setReferenceIds((current) =>
                    current.includes(asset.version.id)
                      ? current.filter((id) => id !== asset.version.id)
                      : [...current, asset.version.id]
                  )
                }
                type="button"
              >
                <div className="techlit-media-card__visual">Image</div>
                <div className="techlit-media-card__meta">
                  <strong>{asset.name}</strong>
                  <Badge tone={referenceIds.includes(asset.version.id) ? "accent" : "neutral"}>
                    {referenceIds.includes(asset.version.id) ? "Selected" : asset.rights_status}
                  </Badge>
                </div>
              </button>
            ))}
          </MediaGrid>
        </div>
      </Dialog>
      <Dialog onClose={() => setCastOpen(false)} open={castOpen} title="Cast Builder">
        <div style={{ display: "grid", gap: 12 }}>
          <p style={{ color: "var(--techlit-text-muted)", margin: 0 }}>
            Eight structured steps produce an H3 Image three-panel sheet and optional Character Element.
          </p>
          <div className="techlit-quick-grid">
            <OptionCard
              description="Select the visual genre used to shape casting, wardrobe, and performance."
              imageSrc={optionImage("genre", castFields.genre)}
              onSelect={() => setCastPicker("genre")}
              selected
              title={`Genre: ${optionLabel("genre", castFields.genre)}`}
            />
            <OptionCard
              description="Select the period lock used for wardrobe, technology, and production design."
              imageSrc={optionImage("era", castFields.era)}
              onSelect={() => setCastPicker("era")}
              selected
              title={`Era: ${optionLabel("era", castFields.era)}`}
            />
          </div>
          {castFieldLabels.map(([field, label]) => (
            <label className="techlit-field" key={field}>
              <span>{label}</span>
              <input
                className="techlit-input"
                onChange={(event) =>
                  setCastFields((current) => ({ ...current, [field]: event.target.value }))
                }
                value={castFields[field]}
              />
            </label>
          ))}
          <div style={{ display: "flex", justifyContent: "space-between", gap: 8 }}>
            <Button onClick={() => setCastFields(castDefaults)} variant="ghost">
              Randomize
            </Button>
            <Button onClick={() => void generateCast()} variant="primary">
              Generate cast
            </Button>
          </div>
        </div>
      </Dialog>
      <Dialog onClose={() => setLocationOpen(false)} open={locationOpen} title="Location Builder">
        <div style={{ display: "grid", gap: 12 }}>
          <label className="techlit-field">
            <span>Location prompt</span>
            <textarea
              className="techlit-textarea"
              onChange={(event) =>
                setLocationForm((current) => ({ ...current, prompt: event.target.value }))
              }
              value={locationForm.prompt}
            />
          </label>
          <div className="techlit-quick-grid">
            <label className="techlit-field">
              <span>Dominant palette</span>
              <input
                className="techlit-input"
                onChange={(event) =>
                  setLocationForm((current) => ({ ...current, dominant: event.target.value }))
                }
                value={locationForm.dominant}
              />
            </label>
            <label className="techlit-field">
              <span>Secondary palette</span>
              <input
                className="techlit-input"
                onChange={(event) =>
                  setLocationForm((current) => ({ ...current, secondary: event.target.value }))
                }
                value={locationForm.secondary}
              />
            </label>
            <OptionCard
              description="Choose the capture system that matches the location plate's period and texture."
              imageSrc={optionImage("camera_setup", locationCamera)}
              onSelect={() => setLocationPicker("camera_setup")}
              selected
              title={`Camera: ${optionLabel("camera_setup", locationCamera)}`}
            />
            <OptionCard
              description="Choose the lighting logic that controls source, direction, and exposure priority."
              imageSrc={optionImage("lighting", locationLighting)}
              onSelect={() => setLocationPicker("lighting")}
              selected
              title={`Lighting: ${optionLabel("lighting", locationLighting)}`}
            />
          </div>
          <div>
            <Button onClick={() => void generateLocation()} variant="primary">
              Generate location
            </Button>
          </div>
        </div>
      </Dialog>
      <Dialog onClose={() => setEditOpen(false)} open={editOpen} title="Edit image">
        <div style={{ display: "grid", gap: 12 }}>
          <p style={{ color: "var(--techlit-text-muted)", margin: 0 }}>
            Source: {selectedAsset?.name ?? "None"}
          </p>
          <label className="techlit-field">
            <span>One narrow change</span>
            <textarea
              className="techlit-textarea"
              onChange={(event) => setEditGoal(event.target.value)}
              value={editGoal}
            />
          </label>
          <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
            <Button onClick={() => setEditOpen(false)}>Cancel</Button>
            <Button disabled={!editGoal.trim()} onClick={() => void editSelected()} variant="primary">
              Commit edit
            </Button>
          </div>
        </div>
      </Dialog>
      <OptionPickerDialog
        category="genre"
        onClose={() => setCastPicker(null)}
        onSelect={(slug) => setCastFields((current) => ({ ...current, genre: slug }))}
        open={castPicker === "genre"}
        title="Cast Genre"
        value={castFields.genre}
      />
      <OptionPickerDialog
        category="era"
        onClose={() => setCastPicker(null)}
        onSelect={(slug) => setCastFields((current) => ({ ...current, era: slug }))}
        open={castPicker === "era"}
        title="Cast Era"
        value={castFields.era}
      />
      <OptionPickerDialog
        category="camera_setup"
        onClose={() => setLocationPicker(null)}
        onSelect={setLocationCamera}
        open={locationPicker === "camera_setup"}
        title="Location Camera"
        value={locationCamera}
      />
      <OptionPickerDialog
        category="lighting"
        onClose={() => setLocationPicker(null)}
        onSelect={setLocationLighting}
        open={locationPicker === "lighting"}
        title="Location Lighting"
        value={locationLighting}
      />
    </div>
  );
}
