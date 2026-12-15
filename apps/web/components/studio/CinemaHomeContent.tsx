import Link from "next/link";
import { Badge, MediaCard, MediaGrid } from "@techlit/ui";
import { mediaItems, projects, quickLinks } from "@/lib/studio-mock";

export function CinemaHomeContent() {
  return (
    <div style={{ display: "grid", gap: 24 }}>
      <section className="techlit-hero">
        <Badge tone="accent">Cinema Studio</Badge>
        <h1>Bring your stories to life</h1>
        <p>
          Maintain character, location, prop, voice, and continuity state across an entire project
          while routing every generation through the approved H3 and GPT Image providers.
        </p>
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
          <h2 style={{ margin: 0 }}>Recent projects</h2>
          <Link href="/p/test-ad">All projects →</Link>
        </div>
        <div className="techlit-quick-grid">
          {projects.map((project) => (
            <Link className="techlit-quick-card" href={`/p/${project.slug}`} key={project.slug}>
              <Badge>{project.genre}</Badge>
              <strong style={{ fontSize: 18 }}>{project.title}</strong>
              <span style={{ color: "var(--techlit-text-muted)" }}>
                {project.status} · Updated {project.updated}
              </span>
            </Link>
          ))}
        </div>
      </section>
      <section style={{ display: "grid", gap: 12 }}>
        <h2 style={{ margin: 0 }}>Recent generations</h2>
        <MediaGrid>
          {mediaItems.slice(0, 4).map((item) => (
            <MediaCard aspect={item.kind as "image" | "video" | "audio"} key={item.id} label={item.label} title={item.title} />
          ))}
        </MediaGrid>
      </section>
    </div>
  );
}
