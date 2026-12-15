"use client";

import type { ReactNode } from "react";
import { useState } from "react";
import { Button } from "./button";
import { ReferenceTray, type ReferenceItem } from "./media";

export interface ControlPillProps {
  label: string;
  value: string;
  onClick?: () => void;
}

export function ControlPill({ label, value, onClick }: ControlPillProps) {
  return (
    <button className="techlit-control-pill" onClick={onClick} type="button">
      <span aria-hidden="true">◈</span>
      <span>
        {label}: <strong>{value}</strong>
      </span>
    </button>
  );
}

export interface CostEstimateProps {
  amount: string;
  label?: string;
}

export function CostEstimate({ amount, label = "Estimated cost" }: CostEstimateProps) {
  return (
    <div className="techlit-cost" role="status">
      <strong>{amount}</strong>
      <span>{label}</span>
    </div>
  );
}

export interface GenerateButtonProps {
  label?: string;
  disabled?: boolean;
  onClick?: () => void;
}

export function GenerateButton({ label = "Generate", disabled, onClick }: GenerateButtonProps) {
  return (
    <Button className="techlit-generate-button" disabled={disabled} onClick={onClick} variant="primary">
      {label}
    </Button>
  );
}

export interface ComposerProps {
  promptLabel: string;
  placeholder: string;
  value: string;
  references: readonly ReferenceItem[];
  controls: ReactNode;
  estimate: ReactNode;
  submitLabel: string;
  onChange: (value: string) => void;
  onSubmit: () => void;
  onAddReference?: () => void;
  onAddElement?: () => void;
}

export function Composer({
  promptLabel,
  placeholder,
  value,
  references,
  controls,
  estimate,
  submitLabel,
  onChange,
  onSubmit,
  onAddReference,
  onAddElement
}: ComposerProps) {
  const [submitting] = useState(false);
  return (
    <form
      className="techlit-composer"
      onSubmit={(event) => {
        event.preventDefault();
        onSubmit();
      }}
    >
      <div className="techlit-composer__input">
        <ReferenceTray items={references} />
        <textarea
          aria-label={promptLabel}
          className="techlit-textarea"
          onChange={(event) => onChange(event.target.value)}
          placeholder={placeholder}
          value={value}
        />
        <div className="techlit-composer__controls">
          <Button aria-label="Attach reference" onClick={onAddReference} type="button" variant="ghost">
            ＋
          </Button>
          <Button aria-label="Insert Element" onClick={onAddElement} type="button" variant="ghost">
            @
          </Button>
          {controls}
        </div>
      </div>
      <div style={{ display: "grid", gap: 8, justifyItems: "stretch" }}>
        {estimate}
        <GenerateButton disabled={submitting || value.trim().length === 0} label={submitLabel} />
      </div>
    </form>
  );
}

export interface ModelPickerProps {
  modality: "image" | "video";
  value: string;
  onChange: (value: string) => void;
}

const imageModels = [
  { value: "minimax_h3_image", label: "MiniMax H3 Image" },
  { value: "gpt_image", label: "GPT Image" }
] as const;

const videoModels = [
  { value: "minimax_h3_ref2va", label: "MiniMax H3 Ref2VA" },
  { value: "minimax_h3_fl2va", label: "MiniMax H3 FL2VA" }
] as const;

export function ModelPicker({ modality, value, onChange }: ModelPickerProps) {
  const options = modality === "image" ? imageModels : videoModels;
  const selected = options.find((option) => option.value === value) ?? options[0];
  return (
    <label className="techlit-control-pill" style={{ paddingRight: 8 }}>
      <span aria-hidden="true">◉</span>
      <span className="techlit-sr-only">Model</span>
      <select
        aria-label="Model"
        onChange={(event) => onChange(event.target.value)}
        style={{ background: "transparent", border: 0, color: "inherit", fontWeight: 700 }}
        value={selected.value}
      >
        {options.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </label>
  );
}
