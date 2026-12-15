"use client";

import type { ReactNode } from "react";
import { useState } from "react";
import { Button } from "./button";
import { Tabs } from "./controls";

export interface InspectorProps {
  author: string;
  title: string;
  prompt?: string;
  details: readonly { label: string; value: string }[];
  info?: ReactNode;
  edit?: ReactNode;
  comments?: ReactNode;
  onClose?: () => void;
}

export function Inspector({ author, title, prompt, details, info, edit, comments, onClose }: InspectorProps) {
  const [active, setActive] = useState("info");
  return (
    <aside aria-label={`${title} inspector`} className="techlit-inspector">
      <div className="techlit-inspector__header">
        <div>
          <strong>{author}</strong>
          <div style={{ color: "var(--techlit-text-muted)", fontSize: 12 }}>{title}</div>
        </div>
        {onClose ? (
          <Button aria-label="Close inspector" onClick={onClose} variant="ghost">
            ×
          </Button>
        ) : null}
      </div>
      <div className="techlit-inspector__body">
        <Tabs
          activeId={active}
          items={[
            { id: "info", label: "Info" },
            { id: "edit", label: "Edit" },
            { id: "comments", label: "Comments" }
          ]}
          label="Inspector tabs"
          onChange={setActive}
        />
        <div style={{ display: "grid", gap: 16, marginTop: 16 }}>
          {active === "info" ? (
            <>
              {prompt ? (
                <section className="techlit-card" style={{ display: "grid", gap: 8, padding: 12 }}>
                  <strong>Prompt</strong>
                  <p style={{ margin: 0, color: "var(--techlit-text-muted)" }}>{prompt}</p>
                </section>
              ) : null}
              <section className="techlit-card" style={{ display: "grid", gap: 8, padding: 12 }}>
                <strong>Details</strong>
                {details.map((detail) => (
                  <div key={detail.label} style={{ display: "flex", justifyContent: "space-between", gap: 12 }}>
                    <span style={{ color: "var(--techlit-text-muted)" }}>{detail.label}</span>
                    <span>{detail.value}</span>
                  </div>
                ))}
              </section>
              {info}
            </>
          ) : null}
          {active === "edit" ? edit : null}
          {active === "comments" ? comments : null}
        </div>
      </div>
    </aside>
  );
}
