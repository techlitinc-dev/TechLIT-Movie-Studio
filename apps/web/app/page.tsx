import Link from "next/link";
import { Badge } from "@techlit/ui";
import { FoundationStatus } from "@/components/FoundationStatus";
import { MainShell } from "@/components/layout/MainShell";
import { projects, quickLinks } from "@/lib/studio-mock";

export default function Home() {
  return (
    <MainShell>
      <main className="techlit-page" style={{ display: "grid", gap: 24 }}>
        <section className="techlit-hero">
          <Badge tone="accent">Phase 01 design system</Badge>
          <h1>Build films with controlled AI production</h1>
          <p>
            A Higgsfield-inspired workspace rebuilt around approved MiniMax H3, GPT Image,
            OpenAI-compatible story endpoints, ComfyUI, and explicit cloud execution.
          </p>
        </section>
        <section aria-label="Quick launch" className="techlit-quick-grid">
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
            <Link href="/studio">Cinema Studio →</Link>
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
        <FoundationStatus />
      </main>
    </MainShell>
  );
}
