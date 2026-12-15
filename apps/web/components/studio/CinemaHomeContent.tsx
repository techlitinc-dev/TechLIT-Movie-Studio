"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { Badge, Button, Dialog, MediaCard, MediaGrid } from "@techlit/ui";
import { StudioIcon, type StudioIconName } from "@/components/studio/StudioIcon";
import { API_BASE_URL, apiFetch, DEV_WORKSPACE_ID } from "@/lib/api";
import { heroPlaceholder, mediaPlaceholder, projectPlaceholder } from "@/lib/placeholders";
import { mediaItems, quickLinks } from "@/lib/studio-mock";
import type { Project } from "@/lib/studio-types";

const quickLinkIcons: Record<string, StudioIconName> = {
  Image: "image",
  Video: "video",
  Audio: "sparkles",
  Studio: "sequence"
};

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
    <div className="techlit-cinema-home">
      <section className="techlit-cinema-hero">
        <div className="techlit-cinema-hero__content">
          <div className="techlit-cinema-eyebrow">
            <span aria-hidden="true" />
            The AI Movie Studio
          </div>
          <h1>
            Direct your vision.
            <span>Frame by frame.</span>
          </h1>
          <p>
            From the first idea to the final cut, keep every character, location, and shot in
            perfect continuity. One creative space for your entire film.
          </p>
          <div className="techlit-cinema-hero__actions">
            <Button onClick={() => setProjectDialogOpen(true)} variant="primary">
              <StudioIcon name="plus" size={18} />
              New project
            </Button>
            <Link className="techlit-cinema-hero__secondary" href="/p/test-ad/story">
              Explore the studio
              <StudioIcon name="arrow-up-right" size={17} />
            </Link>
          </div>
          <div className="techlit-cinema-hero__proof">
            <span className="techlit-cinema-hero__proof-icon">
              <StudioIcon name="review" size={17} />
            </span>
            <span><strong>Built for continuity.</strong> Designed for creative control.</span>
          </div>
        </div>
        <div className="techlit-cinema-hero__visual">
          <img alt="A cinematic directing suite with multiple film scenes" src={heroPlaceholder} />
          <div className="techlit-cinema-hero__visual-shade" />
          <div className="techlit-cinema-scene-card">
            <span className="techlit-cinema-scene-card__icon">
              <StudioIcon name="video" size={18} />
            </span>
            <span>
              <small>Scene 01 · Shot 04</small>
              <strong>Your story, in motion</strong>
            </span>
            <span className="techlit-cinema-scene-card__status">Ready</span>
          </div>
          <div className="techlit-cinema-continuity-chip">
            <span aria-hidden="true" />
            Continuity locked
          </div>
        </div>
      </section>

      <section aria-labelledby="create-heading" className="techlit-cinema-section">
        <div className="techlit-cinema-section__header">
          <div>
            <span className="techlit-cinema-kicker">Start creating</span>
            <h2 id="create-heading">What will you make today?</h2>
          </div>
          <span className="techlit-cinema-section__hint">Choose a creative workspace</span>
        </div>
        <div className="techlit-cinema-studio-grid">
          {quickLinks.map((item, index) => (
            <Link className="techlit-cinema-studio-card" href={item.href} key={item.href}>
              <div className="techlit-cinema-studio-card__top">
                <span className="techlit-cinema-studio-card__icon">
                  <StudioIcon name={quickLinkIcons[item.badge] ?? "sparkles"} size={22} />
                </span>
                <span className="techlit-cinema-studio-card__number">0{index + 1}</span>
              </div>
              <div>
                <h3>{item.title}</h3>
                <p>{item.description}</p>
              </div>
              <span className="techlit-cinema-studio-card__link">
                Open workspace
                <StudioIcon name="arrow-up-right" size={16} />
              </span>
            </Link>
          ))}
        </div>
      </section>

      <section aria-labelledby="projects-heading" className="techlit-cinema-section">
        <div className="techlit-cinema-section__header">
          <div>
            <span className="techlit-cinema-kicker">Your stories</span>
            <h2 id="projects-heading">Projects</h2>
          </div>
          <div className="techlit-cinema-section__actions">
            <span>{loading ? "Loading…" : `${projects.length} project${projects.length === 1 ? "" : "s"}`}</span>
            <Button onClick={() => setProjectDialogOpen(true)} variant="ghost">
              <StudioIcon name="plus" size={16} />
              New project
            </Button>
          </div>
        </div>
        {error ? <p className="techlit-cinema-notice" role="alert">{error}</p> : null}
        <div className="techlit-cinema-project-grid">
          {projects.map((project) => (
            <Link className="techlit-cinema-project-card" href={`/p/${project.slug}`} key={project.id}>
              <div className="techlit-cinema-project-card__visual">
                <img alt="" src={projectPlaceholder} />
                <Badge tone={project.status === "approved" ? "success" : "accent"}>{project.status}</Badge>
                <span className="techlit-cinema-project-card__open">
                  <StudioIcon name="arrow-up-right" size={19} />
                </span>
              </div>
              <div className="techlit-cinema-project-card__body">
                <div>
                  <h3>{project.title}</h3>
                  <span>Created {new Date(project.created_at).toLocaleDateString()}</span>
                </div>
                <span className="techlit-cinema-project-card__mode">
                  <i className={project.desired_mode === "cloud" ? "is-cloud" : undefined} />
                  {project.desired_mode}
                </span>
              </div>
            </Link>
          ))}
          {!loading && projects.length === 0 ? (
            <button className="techlit-cinema-project-empty" onClick={() => setProjectDialogOpen(true)} type="button">
              <span><StudioIcon name="plus" size={24} /></span>
              <strong>Create your first project</strong>
              <small>Turn your next idea into a cinematic world.</small>
            </button>
          ) : null}
        </div>
      </section>

      <section aria-labelledby="recent-heading" className="techlit-cinema-section techlit-cinema-section--recent">
        <div className="techlit-cinema-section__header">
          <div>
            <span className="techlit-cinema-kicker">Fresh from the studio</span>
            <h2 id="recent-heading">Recent generations</h2>
          </div>
          <Link className="techlit-cinema-text-link" href="/assets">
            View all assets
            <StudioIcon name="arrow-up-right" size={16} />
          </Link>
        </div>
        <MediaGrid>
          {mediaItems.slice(0, 4).map((item) => (
            <MediaCard
              aspect={item.kind as "image" | "video" | "audio"}
              imageSrc={mediaPlaceholder(item.kind)}
              key={item.id}
              label={item.label}
              title={item.title}
            />
          ))}
        </MediaGrid>
      </section>
      <Dialog onClose={() => setProjectDialogOpen(false)} open={projectDialogOpen} title="Create a new project">
        <form
          className="techlit-cinema-project-form"
          onSubmit={(event) => {
            event.preventDefault();
            if (title.trim()) void createProject();
          }}
        >
          <div className="techlit-cinema-project-form__intro">
            <span><StudioIcon name="sparkles" size={20} /></span>
            <p>Every great film starts with a single idea. What will yours be called?</p>
          </div>
          <label className="techlit-field">
            <span>Project title</span>
            <input
              autoFocus
              className="techlit-input"
              onChange={(event) => setTitle(event.target.value)}
              placeholder="e.g. The Last Horizon"
              value={title}
            />
          </label>
          <p className="techlit-cinema-project-form__note">
            Your project starts privately in local mode. You can enable cloud generation later.
            <span>API: {API_BASE_URL}</span>
          </p>
          <div className="techlit-cinema-project-form__actions">
            <Button onClick={() => setProjectDialogOpen(false)}>Cancel</Button>
            <Button disabled={title.trim().length === 0} type="submit" variant="primary">
              Create project
              <StudioIcon name="arrow-up-right" size={16} />
            </Button>
          </div>
        </form>
      </Dialog>
    </div>
  );
}
