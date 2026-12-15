"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { useEffect, useState } from "react";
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
import { OptionPickerDialog } from "@/components/options/OptionPickerDialog";
import { StudioSwitcher } from "@/components/layout/StudioSwitcher";
import { StudioIcon, type StudioIconName } from "@/components/studio/StudioIcon";
import { optionLabel, type OptionCategory } from "@/lib/option-thumbnails";
import { elementReferences } from "@/lib/studio-mock";

interface NavigationItem {
  path: string;
  label: string;
  icon: StudioIconName;
  global?: boolean;
}

const navigationGroups: readonly { label: string; items: readonly NavigationItem[] }[] = [
  {
    label: "Workspace",
    items: [
      { path: "/studio", label: "Home", icon: "home", global: true },
      { path: "", label: "Project overview", icon: "grid" },
      { path: "/brief", label: "Project brief", icon: "brief" }
    ]
  },
  {
    label: "Create",
    items: [
      { path: "/story", label: "Story", icon: "story" },
      { path: "/shots", label: "Shot cards", icon: "shots" },
      { path: "/sequence", label: "Sequence", icon: "sequence" }
    ]
  },
  {
    label: "Finish",
    items: [
      { path: "/review", label: "Review", icon: "review" },
      { path: "/timeline", label: "Timeline", icon: "timeline" }
    ]
  },
  {
    label: "Library",
    items: [
      { path: "/elements", label: "Elements", icon: "elements" },
      { path: "/canvas", label: "Canvas", icon: "canvas" },
      { path: "/settings", label: "Settings", icon: "settings" }
    ]
  }
];

export interface StudioShellProps {
  title: string;
  children: ReactNode;
  showDirector?: boolean;
}

export function StudioShell({ title, children, showDirector = true }: StudioShellProps) {
  const pathname = usePathname();
  const projectSlug = pathname.match(/^\/p\/([^/]+)/)?.[1];
  const projectRoot = projectSlug ? `/p/${projectSlug}` : "/p/test-ad";
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [studioSwitcherOpen, setStudioSwitcherOpen] = useState(false);
  const [directorOpen, setDirectorOpen] = useState(true);
  const [mode, setMode] = useState<"image" | "video">("video");
  const [prompt, setPrompt] = useState("");
  const [model, setModel] = useState(mode === "image" ? "minimax_h3_image" : "minimax_h3_ref2va");
  const [batch, setBatch] = useState(1);
  const [activePicker, setActivePicker] = useState<OptionCategory | null>(null);
  const [genre, setGenre] = useState("general");
  const [era, setEra] = useState("modern");
  const [style, setStyle] = useState("general");
  const [cameraSetup, setCameraSetup] = useState("modern_digital");
  const [lensCharacter, setLensCharacter] = useState("clean_sharp");
  const [motion, setMotion] = useState("static");
  const [lighting, setLighting] = useState("window_light");

  const pickerConfig = {
    genre: { title: "Genre", value: genre, onSelect: setGenre },
    era: { title: "Era", value: era, onSelect: setEra },
    style: { title: "Style", value: style, onSelect: setStyle },
    camera_setup: { title: "Camera Setup", value: cameraSetup, onSelect: setCameraSetup },
    lens_character: { title: "Lens Character", value: lensCharacter, onSelect: setLensCharacter },
    motion: { title: "Camera Movement", value: motion, onSelect: setMotion },
    lighting: { title: "Lighting", value: lighting, onSelect: setLighting }
  };

  useEffect(() => {
    setSidebarOpen(false);
  }, [pathname]);

  useEffect(() => {
    if (window.matchMedia("(max-width: 767px)").matches) {
      setDirectorOpen(false);
    }
  }, []);

  function switchMode(nextMode: "image" | "video") {
    setMode(nextMode);
    setModel(nextMode === "image" ? "minimax_h3_image" : "minimax_h3_ref2va");
  }

  return (
    <div className="techlit-ui techlit-studio-shell">
      <div aria-hidden="true" className="techlit-studio-ambient" />
      <button
        aria-label="Close Studio navigation"
        className="techlit-studio-sidebar-backdrop"
        data-open={sidebarOpen}
        onClick={() => setSidebarOpen(false)}
        type="button"
      />
      <aside
        aria-label="Studio navigation"
        className="techlit-studio-sidebar"
        data-open={sidebarOpen}
        id="studio-navigation"
      >
        <div className="techlit-studio-sidebar__top">
          <button
            aria-haspopup="dialog"
            className="techlit-studio-brand"
            onClick={() => setStudioSwitcherOpen(true)}
            type="button"
          >
            <span className="techlit-studio-brand__mark">
              <StudioIcon name="sparkles" size={22} />
            </span>
            <span>
              <strong>TechLIT</strong>
              <small>Movie Studio</small>
            </span>
            <StudioIcon name="chevron-down" size={14} />
          </button>
          <Link className="techlit-studio-back-link" href="/">
            <StudioIcon name="arrow-left" size={16} />
            Main app
          </Link>
        </div>
        <nav className="techlit-studio-sidebar__main">
          {navigationGroups.map((group) => (
            <div className="techlit-studio-nav-group" key={group.label}>
              <span className="techlit-studio-nav-label">{group.label}</span>
              <div className="techlit-studio-nav">
                {group.items.map((item) => {
                  const href = item.global ? item.path : `${projectRoot}${item.path}`;
                  return (
                    <Link
                      aria-current={pathname === href ? "page" : undefined}
                      href={href}
                      key={href}
                      title={item.label}
                    >
                      <StudioIcon name={item.icon} size={18} />
                      <span>{item.label}</span>
                    </Link>
                  );
                })}
              </div>
            </div>
          ))}
          <div className="techlit-studio-nav-group techlit-studio-nav-group--folders">
            <span className="techlit-studio-nav-label">Folders</span>
            <div className="techlit-studio-nav">
              <Link href={projectRoot}>
                <StudioIcon name="folder" size={18} />
                <span>All assets</span>
              </Link>
              <Link href={`${projectRoot}/trash`}>
                <StudioIcon name="trash" size={18} />
                <span>Trash</span>
              </Link>
            </div>
          </div>
        </nav>
        <div className="techlit-studio-sidebar__bottom">
          <div className="techlit-studio-runtime">
            <div className="techlit-studio-runtime__status">
              <span aria-hidden="true" className="techlit-status-dot" />
              <CloudModeBadge mode="local" />
            </div>
            <span className="techlit-studio-runtime__detail">RunPod bii5d425kp</span>
          </div>
          <div className="techlit-studio-profile">
            <span aria-hidden="true" className="techlit-studio-avatar">DW</span>
            <span>
              <strong>Dev Workspace</strong>
              <small>Local workspace</small>
            </span>
            <Badge tone="accent">Pro</Badge>
          </div>
        </div>
      </aside>
      <section className="techlit-studio-content">
        <header className="techlit-studio-topbar">
          <Button
            aria-controls="studio-navigation"
            aria-expanded={sidebarOpen}
            aria-label="Open Studio navigation"
            className="techlit-studio-menu-button"
            onClick={() => setSidebarOpen(true)}
            variant="ghost"
          >
            <StudioIcon name="menu" />
          </Button>
          <div className="techlit-studio-topbar__title">
            <span>Movie Studio / Workspace</span>
            <strong>{title}</strong>
          </div>
          <div className="techlit-studio-topbar__actions">
            <Button variant="ghost">
              <StudioIcon name="filter" size={17} />
              <span>Filter</span>
            </Button>
            <Button variant="ghost">
              <StudioIcon name="grid" size={17} />
              <span>View</span>
            </Button>
            <span aria-hidden="true" className="techlit-studio-topbar__divider" />
            <Button variant="ghost">
              <StudioIcon name="upload" size={17} />
              <span>Upload</span>
            </Button>
            <Button variant="ghost">
              <StudioIcon name="share" size={17} />
              <span>Share</span>
            </Button>
            <Button variant="primary">
              Publish
              <StudioIcon name="arrow-up-right" size={16} />
            </Button>
          </div>
        </header>
        <main className="techlit-studio-main">{children}</main>
        {showDirector ? (
        <footer className="techlit-studio-composer-zone" data-open={directorOpen}>
          <div className="techlit-director-header">
            <button
              aria-controls="studio-director-panel"
              aria-expanded={directorOpen}
              className="techlit-director-toggle"
              onClick={() => setDirectorOpen((open) => !open)}
              type="button"
            >
              <span className="techlit-director-toggle__icon">
                <StudioIcon name="sparkles" size={18} />
              </span>
              <span>
                <strong>AI Director</strong>
                <small>Shape your next shot with creative intelligence</small>
              </span>
            </button>
            <div className="techlit-director-header__meta">
              <span><kbd>@</kbd> Add Elements</span>
              <span className="techlit-director-ready"><i /> Ready</span>
              <button
                aria-label={directorOpen ? "Collapse AI Director" : "Expand AI Director"}
                onClick={() => setDirectorOpen((open) => !open)}
                type="button"
              >
                <StudioIcon className={directorOpen ? "is-open" : undefined} name="chevron-down" size={18} />
              </button>
            </div>
          </div>
          {directorOpen ? (
            <div className="techlit-director-panel" id="studio-director-panel">
              <div className="techlit-director-pills" aria-label="Creative direction">
                <ControlPill label="Genre" onClick={() => setActivePicker("genre")} value={optionLabel("genre", genre)} />
                <ControlPill label="Era" onClick={() => setActivePicker("era")} value={optionLabel("era", era)} />
                <ControlPill label="Style" onClick={() => setActivePicker("style")} value={optionLabel("style", style)} />
                <ControlPill label="Camera" onClick={() => setActivePicker("camera_setup")} value={optionLabel("camera_setup", cameraSetup)} />
                <ControlPill label="Lens" onClick={() => setActivePicker("lens_character")} value={optionLabel("lens_character", lensCharacter)} />
                <ControlPill label="Motion" onClick={() => setActivePicker("motion")} value={optionLabel("motion", motion)} />
                <ControlPill label="Lighting" onClick={() => setActivePicker("lighting")} value={optionLabel("lighting", lighting)} />
              </div>
              <div className="techlit-composer-row">
                <div className="techlit-mode-switch" role="group" aria-label="Composer mode">
                  <button aria-pressed={mode === "image"} onClick={() => switchMode("image")} title="Image mode" type="button">
                    <StudioIcon name="image" />
                    <span>Image</span>
                  </button>
                  <button aria-pressed={mode === "video"} onClick={() => switchMode("video")} title="Video mode" type="button">
                    <StudioIcon name="video" />
                    <span>Video</span>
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
                  placeholder="Describe your scene — use @ to add characters & locations"
                  promptLabel="Scene direction"
                  references={elementReferences}
                  submitLabel="Generate"
                  value={prompt}
                />
              </div>
            </div>
          ) : null}
        </footer>
        ) : null}
      </section>
      {activePicker ? (
        <OptionPickerDialog
          category={activePicker}
          onClose={() => setActivePicker(null)}
          open
          {...pickerConfig[activePicker]}
        />
      ) : null}
      <StudioSwitcher onClose={() => setStudioSwitcherOpen(false)} open={studioSwitcherOpen} />
    </div>
  );
}
