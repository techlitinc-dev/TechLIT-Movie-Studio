"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { useState } from "react";
import {
  Badge,
  Button,
  CloudModeBadge,
  Composer,
  ControlPill,
  CostEstimate,
  ModelPicker,
  Stepper
} from "@techlit/ui";
import { elementReferences } from "@/lib/studio-mock";

const sidebarItems = [
  { href: "/studio", label: "Home" },
  { href: "/p/test-ad", label: "Project workspace" },
  { href: "/p/test-ad/brief", label: "Project brief" },
  { href: "/p/test-ad/story", label: "Story" },
  { href: "/p/test-ad/shots", label: "Shots" },
  { href: "/p/test-ad/sequence", label: "Sequence" },
  { href: "/p/test-ad/review", label: "Review" },
  { href: "/p/test-ad/timeline", label: "Timeline" },
  { href: "/p/test-ad/elements", label: "Elements" },
  { href: "/p/test-ad/canvas", label: "Canvas" },
  { href: "/p/test-ad/timeline", label: "Timeline" },
  { href: "/p/test-ad/settings", label: "Settings" }
];

export interface StudioShellProps {
  title: string;
  children: ReactNode;
}

export function StudioShell({ title, children }: StudioShellProps) {
  const pathname = usePathname();
  const [mode, setMode] = useState<"image" | "video">("video");
  const [prompt, setPrompt] = useState("");
  const [model, setModel] = useState(mode === "image" ? "minimax_h3_image" : "minimax_h3_ref2va");
  const [batch, setBatch] = useState(1);

  function switchMode(nextMode: "image" | "video") {
    setMode(nextMode);
    setModel(nextMode === "image" ? "minimax_h3_image" : "minimax_h3_ref2va");
  }

  return (
    <div className="techlit-ui techlit-studio-shell">
      <aside className="techlit-studio-sidebar">
        <div className="techlit-studio-sidebar__top techlit-studio-nav">
          <Link href="/" style={{ fontWeight: 900 }}>
            ← Main app
          </Link>
          <Link href="/studio" style={{ fontWeight: 900 }}>
            ⌘ Cinema Studio
          </Link>
        </div>
        <div className="techlit-studio-sidebar__main techlit-studio-nav">
          {sidebarItems.map((item) => (
            <Link
              aria-current={pathname === item.href ? "page" : undefined}
              href={item.href}
              key={item.href}
            >
              {item.label}
            </Link>
          ))}
          <div style={{ color: "var(--techlit-text-subtle)", fontSize: 12, fontWeight: 800, margin: "14px 0 4px", padding: "0 12px", textTransform: "uppercase" }}>
            Folders
          </div>
          <Link href="/p/test-ad">All assets</Link>
          <Link href="/p/test-ad/trash">Trash</Link>
        </div>
        <div className="techlit-studio-sidebar__bottom" style={{ display: "grid", gap: 10 }}>
          <CloudModeBadge mode="local" />
          <Badge tone="accent">RunPod bii5d425kp</Badge>
        </div>
      </aside>
      <section className="techlit-studio-content">
        <header className="techlit-studio-topbar">
          <strong className="techlit-studio-topbar__title">{title}</strong>
          <Button variant="ghost">Filter</Button>
          <Button variant="ghost">View</Button>
          <Button variant="ghost">Upload</Button>
          <Button variant="ghost">Share</Button>
          <Button variant="primary">Publish</Button>
        </header>
        <main className="techlit-studio-main">{children}</main>
        <footer className="techlit-studio-composer-zone">
          <div className="techlit-director-pills">
            <ControlPill label="Genre" value="General" />
            <ControlPill label="Style" value="Auto" />
            <ControlPill label="Camera" value="Auto" />
            <ControlPill label="Lighting" value="Contre-jour" />
          </div>
          <div className="techlit-composer-row">
            <div className="techlit-mode-switch" role="group" aria-label="Composer mode">
              <button aria-pressed={mode === "image"} onClick={() => switchMode("image")} type="button">
                Image
              </button>
              <button aria-pressed={mode === "video"} onClick={() => switchMode("video")} type="button">
                Video
              </button>
            </div>
            <Composer
              controls={
                <>
                  <ModelPicker modality={mode} onChange={setModel} value={model} />
                  <ControlPill label="Aspect" value="16:9" />
                  {mode === "video" ? (
                    <>
                      <ControlPill label="Profile" value="768p" />
                      <ControlPill label="Duration" value="5s" />
                    </>
                  ) : (
                    <>
                      <ControlPill label="Quality" value="High" />
                      <ControlPill label="Size" value="16 MP" />
                    </>
                  )}
                  <Stepper label="Candidate count" max={4} min={1} onChange={setBatch} value={batch} />
                  <ControlPill label="Sound" value="On" />
                </>
              }
              estimate={<CostEstimate amount="$0.42" />}
              onChange={setPrompt}
              onSubmit={() => undefined}
              placeholder="Describe your scene - use @ to add characters & locations"
              promptLabel="Scene direction"
              references={elementReferences}
              submitLabel="Generate"
              value={prompt}
            />
          </div>
        </footer>
      </section>
    </div>
  );
}
