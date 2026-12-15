"use client";

import type { ChangeEvent, ReactNode } from "react";
import { useId, useRef } from "react";

export type BadgeTone = "neutral" | "accent" | "success" | "warning" | "danger";

export interface BadgeProps {
  children: ReactNode;
  tone?: BadgeTone;
}

export function Badge({ children, tone = "neutral" }: BadgeProps) {
  const className = tone === "neutral" ? "techlit-badge" : `techlit-badge techlit-badge--${tone}`;
  return <span className={className}>{children}</span>;
}

export interface TabsProps {
  label: string;
  items: readonly { id: string; label: string }[];
  activeId: string;
  onChange: (id: string) => void;
}

export function Tabs({ label, items, activeId, onChange }: TabsProps) {
  return (
    <div className="techlit-tabs" role="tablist" aria-label={label}>
      {items.map((item) => (
        <button
          aria-selected={item.id === activeId}
          className="techlit-tab"
          key={item.id}
          onClick={() => onChange(item.id)}
          role="tab"
          type="button"
        >
          {item.label}
        </button>
      ))}
    </div>
  );
}

export interface SwitchProps {
  checked: boolean;
  label: string;
  onChange: (checked: boolean) => void;
}

export function Switch({ checked, label, onChange }: SwitchProps) {
  return (
    <button
      aria-checked={checked}
      aria-label={label}
      className="techlit-switch"
      onClick={() => onChange(!checked)}
      role="switch"
      type="button"
    />
  );
}

export interface SliderProps {
  label: string;
  value: number;
  min?: number;
  max?: number;
  step?: number;
  onChange: (value: number) => void;
}

export function Slider({ label, value, min = 0, max = 100, step = 1, onChange }: SliderProps) {
  const id = useId();
  return (
    <label className="techlit-field" htmlFor={id}>
      <span>{label}</span>
      <input
        aria-label={label}
        className="techlit-slider"
        id={id}
        max={max}
        min={min}
        onChange={(event) => onChange(Number(event.target.value))}
        step={step}
        type="range"
        value={value}
      />
    </label>
  );
}

export interface StepperProps {
  label: string;
  value: number;
  min?: number;
  max?: number;
  onChange: (value: number) => void;
}

export function Stepper({ label, value, min = 1, max = 4, onChange }: StepperProps) {
  return (
    <div aria-label={label} className="techlit-stepper">
      <button
        aria-label={`Decrease ${label}`}
        disabled={value <= min}
        onClick={() => onChange(Math.max(min, value - 1))}
        type="button"
      >
        −
      </button>
      <output aria-live="polite">{value}</output>
      <button
        aria-label={`Increase ${label}`}
        disabled={value >= max}
        onClick={() => onChange(Math.min(max, value + 1))}
        type="button"
      >
        +
      </button>
    </div>
  );
}

export interface SelectProps {
  label: string;
  value: string;
  options: readonly { value: string; label: string }[];
  onChange: (value: string) => void;
}

export function Select({ label, value, options, onChange }: SelectProps) {
  const id = useId();
  return (
    <label className="techlit-field" htmlFor={id}>
      <span>{label}</span>
      <select
        className="techlit-select"
        id={id}
        onChange={(event) => onChange(event.target.value)}
        value={value}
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

export interface TextareaProps {
  label: string;
  value: string;
  placeholder?: string;
  maxLength?: number;
  onChange: (value: string) => void;
}

export function Textarea({ label, value, placeholder, maxLength, onChange }: TextareaProps) {
  const id = useId();
  const ref = useRef<HTMLTextAreaElement | null>(null);

  function handleChange(event: ChangeEvent<HTMLTextAreaElement>) {
    onChange(event.target.value);
    const element = ref.current;
    if (element) {
      element.style.height = "auto";
      element.style.height = `${Math.min(element.scrollHeight, 300)}px`;
    }
  }

  return (
    <label className="techlit-field" htmlFor={id}>
      <span>{label}</span>
      <textarea
        aria-label={label}
        className="techlit-textarea"
        id={id}
        maxLength={maxLength}
        onChange={handleChange}
        placeholder={placeholder}
        ref={ref}
        value={value}
      />
    </label>
  );
}
