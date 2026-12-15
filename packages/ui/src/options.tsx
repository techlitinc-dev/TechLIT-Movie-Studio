"use client";

import type { ReactNode } from "react";
import { useState } from "react";

export interface OptionCardProps {
  title: string;
  description: string;
  imageSrc: string;
  selected?: boolean;
  onSelect?: () => void;
}

export function OptionCard({ title, description, imageSrc, selected, onSelect }: OptionCardProps) {
  const [imageFailed, setImageFailed] = useState(false);
  return (
    <button
      aria-pressed={selected}
      className="techlit-option-card"
      data-selected={selected ? "true" : "false"}
      onClick={onSelect}
      type="button"
    >
      {imageFailed ? (
        <span aria-label={title} className="techlit-option-card__fallback" role="img" />
      ) : (
        <img
          alt={title}
          className="techlit-option-card__image"
          loading="lazy"
          onError={() => setImageFailed(true)}
          src={imageSrc}
        />
      )}
      <span className="techlit-option-card__body">
        <strong>{title}</strong>
        <span>{description}</span>
      </span>
    </button>
  );
}

export function OptionGrid({ children }: { children: ReactNode }) {
  return <div className="techlit-option-grid">{children}</div>;
}
