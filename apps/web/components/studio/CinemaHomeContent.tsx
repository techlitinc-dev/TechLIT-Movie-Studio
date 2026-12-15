"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Badge, Button, Dialog, MediaCard, MediaGrid } from "@techlit/ui";
import { API_BASE_URL, apiFetch, DEV_WORKSPACE_ID } from "@/lib/api";
import { mediaItems, quickLinks } from "@/lib/studio-mock";
import type { Project } from "@/lib/studio-types";

export function CinemaHomeContent() {
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectDialogOpen, setProjectDialogOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  async function refresh() {
    setLoading(true);
    try {
      const data = await apiFetch<Project[]>(`/v1/projects?workspace_id=${DEV_WORKSPACE_ID}`);
      setProjects(data);
      setError(null);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to load projects.");
    } finally {
      setLoading(false);
    }
  }

  async function createProject() {
    try {
      await apiFetch<Project>("/v1/projects", {
        method: "POST",
        body: JSON.stringify({ workspace_id: DEV_WORKSPACE_ID, title })
      });
      setProjectDialogOpen(false);
      setTitle("");
      await refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Unable to create project.");
    }
  }

  useEffect(() => {
    void refresh();
  }, []);

  return (
    <div style={{ display: "grid", gap: 24 }}>
      <section className="techlit-hero">
        <Badge tone="accent">Cinema Studio</Badge>
        <h1>Bring your stories to life</h1>
        <p>
          Maintain character, location, prop, voice, and continuity state across an entire project
          while routing every generation through the approved H3 and GPT Image providers.
        </p>
        <div>
          <Button onClick={() => setProjectDialogOpen(true)} variant="primary">
            New project
          </Button>
        </div>
      </section>
      <section aria-label="Project quick links" className="techlit-quick-grid">
        {quickLinks.map((item) => (
          <Link className="techlit-quick-card" href={item.href} key={item.href}>
            <Badge tone="accent">{item.badge}</Badge>
            <strong style={{ fontSize: 18 }}>{item.title}</strong>
            <span style={{ color: "var(--techlit-text-muted)" }}>{item.description}</span>
          </Link>
        ))}
      </section>
      <section style={{ display: "grid", gap: 12 }}>
        <div style={{ alignItems: "center", display: "flex", justifyContent: "space-between" }}>
          <h2 style={{ margin: 0 }}>Projects</h2>
          <span style={{ color: "var(--techlit-text-muted)" }}>
            {loading ? "Loading…" : `${projects.length} project(s)`}
          </span>
        </div>
        {error ? <p role="alert">{error}</p> : null}
        <div className="techlit-quick-grid">
          {projects.map((project) => (
            <Link className="techlit-quick-card" href={`/p/${project.slug}`} key={project.id}>
              <Badge>{project.status}</Badge>
              <strong style={{ fontSize: 18 }}>{project.title}</strong>
              <span style={{ color: "var(--techlit-text-muted)" }}>
                {project.desired_mode} · Created {new Date(project.created_at).toLocaleDateString()}
              </span>
            </Link>
          ))}
        </div>
      </section>
      <section style={{ display: "grid", gap: 12 }}>
        <h2 style={{ margin: 0 }}>Recent generations</h2>
        <MediaGrid>
          {mediaItems.slice(0, 4).map((item) => (
            <MediaCard
              aspect={item.kind as "image" | "video" | "audio"}
              key={item.id}
              label={item.label}
              title={item.title}
            />
          ))}
        </MediaGrid>
      </section>
      <Dialog onClose={() => setProjectDialogOpen(false)} open={projectDialogOpen} title="New project">
        <div style={{ display: "grid", gap: 16 }}>
          <label className="techlit-field">
            <span>Project title</span>
            <input
              className="techlit-input"
              onChange={(event) => setTitle(event.target.value)}
              placeholder="My film"
              value={title}
            />
          </label>
          <p style={{ color: "var(--techlit-text-muted)", margin: 0 }}>
            Projects are private and local-mode by default. API: {API_BASE_URL}
          </p>
          <div style={{ display: "flex", justifyContent: "flex-end", gap: 8 }}>
            <Button onClick={() => setProjectDialogOpen(false)}>Cancel</Button>
            <Button disabled={title.trim().length === 0} onClick={() => void createProject()} variant="primary">
              Create
            </Button>
          </div>
        </div>
      </Dialog>
    </div>
  );
}
