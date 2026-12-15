"use client";

import type { ReactNode } from "react";
import { useState } from "react";
import { Badge } from "./controls";

export interface MediaCardProps {
  title: string;
  label: string;
  aspect?: "image" | "video" | "audio";
  imageSrc?: string;
  children?: ReactNode;
}

const gradients = [
  "linear-gradient(135deg, #334033, #151817)",
  "linear-gradient(135deg, #3b2f35, #171315)",
  "linear-gradient(135deg, #2d3442, #12151b)",
  "linear-gradient(135deg, #3f3a2c, #17150f)"
];

export function MediaCard({
  title,
  label,
  aspect = "image",
  imageSrc,
  children
}: MediaCardProps) {
  const [imageFailed, setImageFailed] = useState(false);
  const gradient = gradients[title.length % gradients.length] ?? gradients[0];
  return (
    <article className="techlit-media-card" data-kind={aspect}>
      {imageSrc && !imageFailed ? (
        <img
          alt={title}
          aria-label={title}
          className="techlit-media-card__image"
          loading="lazy"
          onError={() => setImageFailed(true)}
          role="img"
          src={imageSrc}
        />
      ) : (
        <div aria-label={title} className="techlit-media-card__visual" role="img" style={{ background: gradient }}>
          {aspect === "audio" ? "Audio" : aspect === "video" ? "Video" : "Image"}
        </div>
      )}
      <div className="techlit-media-card__actions">{children}</div>
      <div className="techlit-media-card__meta">
        <strong>{title}</strong>
        <Badge tone="accent">{label}</Badge>
      </div>
    </article>
  );
}

export function MediaGrid({ children }: { children: ReactNode }) {
  return <div className="techlit-media-grid">{children}</div>;
}

export interface ProcessingCardProps {
  title: string;
  description: string;
}

export function ProcessingCard({ title, description }: ProcessingCardProps) {
  return (
    <div aria-busy="true" className="techlit-processing-card">
      <div style={{ display: "grid", gap: 12, width: "min(280px, 80%)" }}>
        <strong>{title}</strong>
        <span className="techlit-progress" />
        <span className="techlit-muted">{description}</span>
      </div>
    </div>
  );
}

export function EmptyState({ title, description, action }: { title: string; description: string; action?: ReactNode }) {
  return (
    <section className="techlit-empty-state">
      <h2>{title}</h2>
      <p>{description}</p>
      {action}
    </section>
  );
}

export interface ReferenceItem {
  id: string;
  label: string;
  color?: string;
}

export interface ReferenceTrayProps {
  items: readonly ReferenceItem[];
  onRemove?: (id: string) => void;
}

export function ReferenceTray({ items, onRemove }: ReferenceTrayProps) {
  if (items.length === 0) return null;
  return (
    <div aria-label="Attached references" className="techlit-reference-tray">
      {items.map((item) => (
        <div className="techlit-reference-tile" key={item.id} title={item.label}>
          <span aria-hidden="true" className="techlit-reference-tile__swatch" style={{ background: item.color ?? "linear-gradient(135deg,#596064,#242729)" }} />
          {onRemove ? (
            <button aria-label={`Remove ${item.label}`} onClick={() => onRemove(item.id)} type="button">
              ×
            </button>
          ) : null}
        </div>
      ))}
    </div>
  );
}

export function ElementToken({ label, color }: { label: string; color?: string }) {
  return (
    <span className="techlit-element-token">
      <span aria-hidden="true" className="techlit-element-token__swatch" style={{ background: color ?? "linear-gradient(135deg,#596064,#242729)" }} />
      {label}
    </span>
  );
}

export interface UploadDropzoneProps {
  label: string;
  description: string;
  onUpload?: () => void;
}

export function UploadDropzone({ label, description, onUpload }: UploadDropzoneProps) {
  return (
    <button className="techlit-upload-dropzone" onClick={onUpload} type="button">
      <span style={{ display: "grid", gap: 8, padding: 16 }}>
        <strong>{label}</strong>
        <span>{description}</span>
      </span>
    </button>
  );
}
