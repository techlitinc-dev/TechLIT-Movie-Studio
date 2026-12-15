"use client";

import { useState } from "react";
import {
  Button,
  Composer,
  ControlPill,
  CostEstimate,
  Dialog,
  MediaCard,
  MediaGrid,
  ModelPicker,
  ProcessingCard,
  Stepper,
  UploadDropzone
} from "@techlit/ui";
import { elementReferences, mediaItems } from "@/lib/studio-mock";

export function ImageStudio() {
  const [prompt, setPrompt] = useState("");
  const [model, setModel] = useState("minimax_h3_image");
  const [quality, setQuality] = useState("High");
  const [size, setSize] = useState("16 MP");
  const [batch, setBatch] = useState(1);
  const [referencesOpen, setReferencesOpen] = useState(false);

  return (
    <div className="techlit-image-canvas">
      <div className="techlit-image-canvas__toolbar">
        <Button variant="ghost">Filter</Button>
        <Button variant="ghost">View</Button>
      </div>
      <div className="techlit-image-canvas__feed">
        <MediaGrid>
          {mediaItems.filter((item) => item.kind === "image").map((item) => (
            <MediaCard aspect="image" key={item.id} label={item.label} title={item.title}>
              <Button variant="ghost">Open</Button>
            </MediaCard>
          ))}
          <ProcessingCard description="H3 Image character sheet is processing locally queued for cloud." title="Processing image" />
        </MediaGrid>
      </div>
      <div className="techlit-image-canvas__composer">
        <Composer
          controls={
            <>
              <ModelPicker modality="image" onChange={setModel} value={model} />
              <ControlPill label="Aspect" value="16:9" />
              <button className="techlit-control-pill" onClick={() => setQuality(quality === "High" ? "Draft" : "High")} type="button">
                <span aria-hidden="true">◇</span>
                <span>
                  Quality: <strong>{quality}</strong>
                </span>
              </button>
              <button className="techlit-control-pill" onClick={() => setSize(size === "16 MP" ? "4 MP" : "16 MP")} type="button">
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
          onSubmit={() => undefined}
          placeholder="Describe the scene you imagine"
          promptLabel="Image direction"
          references={elementReferences}
          submitLabel="Generate"
          value={prompt}
        />
      </div>
      <Dialog onClose={() => setReferencesOpen(false)} open={referencesOpen} title="References">
        <div style={{ display: "grid", gap: 16 }}>
          <UploadDropzone description="Upload images, videos, or audio references" label="Upload media" />
          <MediaGrid>
            {mediaItems.slice(0, 4).map((item) => (
              <MediaCard aspect={item.kind as "image" | "video" | "audio"} key={item.id} label={item.label} title={item.title} />
            ))}
          </MediaGrid>
        </div>
      </Dialog>
    </div>
  );
}
