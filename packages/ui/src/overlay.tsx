"use client";

import type { ReactNode } from "react";
import { useEffect, useId, useRef } from "react";
import { Button } from "./button";

export interface DialogProps {
  open: boolean;
  title: string;
  children: ReactNode;
  onClose: () => void;
}

export function Dialog({ open, title, children, onClose }: DialogProps) {
  const titleId = useId();
  const panelRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const previous = document.activeElement instanceof HTMLElement ? document.activeElement : null;
    panelRef.current?.focus();
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => {
      document.removeEventListener("keydown", handleKeyDown);
      previous?.focus();
    };
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div className="techlit-dialog-backdrop" onMouseDown={(event) => event.target === event.currentTarget && onClose()}>
      <div aria-labelledby={titleId} aria-modal="true" className="techlit-dialog" ref={panelRef} role="dialog" tabIndex={-1}>
        <div className="techlit-dialog__header">
          <h2 id={titleId}>{title}</h2>
          <Button aria-label={`Close ${title}`} onClick={onClose} variant="ghost">
            ×
          </Button>
        </div>
        <div className="techlit-dialog__body">{children}</div>
      </div>
    </div>
  );
}

export interface DrawerProps {
  open: boolean;
  title: string;
  children: ReactNode;
  onClose: () => void;
}

export function Drawer({ open, title, children, onClose }: DrawerProps) {
  const titleId = useId();

  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", handleKeyDown);
    return () => document.removeEventListener("keydown", handleKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <aside aria-labelledby={titleId} className="techlit-drawer" role="dialog">
      <div className="techlit-drawer__header">
        <h2 id={titleId}>{title}</h2>
        <Button aria-label={`Close ${title}`} onClick={onClose} variant="ghost">
          ×
        </Button>
      </div>
      <div className="techlit-drawer__body">{children}</div>
    </aside>
  );
}

export interface PopoverProps {
  open: boolean;
  label: string;
  children: ReactNode;
}

export function Popover({ open, label, children }: PopoverProps) {
  if (!open) return null;
  return (
    <div aria-label={label} className="techlit-popover" role="dialog">
      {children}
    </div>
  );
}

export interface ContextMenuProps {
  label: string;
  items: readonly { id: string; label: string }[];
  onSelect: (id: string) => void;
}

export function ContextMenu({ label, items, onSelect }: ContextMenuProps) {
  return (
    <div aria-label={label} className="techlit-menu" role="menu">
      {items.map((item) => (
        <button key={item.id} onClick={() => onSelect(item.id)} role="menuitem" type="button">
          {item.label}
        </button>
      ))}
    </div>
  );
}

export interface TooltipProps {
  label: string;
  children: ReactNode;
}

export function Tooltip({ label, children }: TooltipProps) {
  return (
    <span style={{ position: "relative", display: "inline-flex" }}>
      {children}
      <span className="techlit-tooltip" role="tooltip">
        {label}
      </span>
    </span>
  );
}

export interface ToastRegionProps {
  toasts: readonly { id: string; message: string }[];
}

export function ToastRegion({ toasts }: ToastRegionProps) {
  return (
    <div aria-live="polite" className="techlit-toast-region">
      {toasts.map((toast) => (
        <div className="techlit-toast" key={toast.id}>
          {toast.message}
        </div>
      ))}
    </div>
  );
}
