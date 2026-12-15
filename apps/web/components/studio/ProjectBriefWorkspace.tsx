import Link from "next/link";
import { Badge } from "@techlit/ui";
import { StudioIcon } from "@/components/studio/StudioIcon";
import { projectPlaceholder } from "@/lib/placeholders";
import type { Project, StoryDocument } from "@/lib/studio-types";

interface ProjectBriefWorkspaceProps {
  project: Project;
  documents: StoryDocument[];
}

const knowledgeDocuments = [
  ["constitution", "Project Constitution"],
  ["story_bible", "Story Bible"],
  ["world_look_bible", "World & Look Bible"],
  ["cast_bible", "Cast Bible"],
  ["asset_registry", "Asset Registry"],
  ["locations_props_bible", "Locations & Props Bible"],
  ["script", "Locked Script"]
] as const;

function textValue(
  content: Record<string, unknown> | undefined,
  keys: readonly string[],
  fallback: string
) {
  for (const key of keys) {
    const value = content?.[key];
    if (typeof value === "string" && value.trim()) return value;
    if (typeof value === "number") return String(value);
    if (Array.isArray(value) && value.every((item) => typeof item === "string") && value.length) {
      return value.join(", ");
    }
  }
  return fallback;
}

export function ProjectBriefWorkspace({ project, documents }: ProjectBriefWorkspaceProps) {
  const constitution = documents.find((document) => document.doc_type === "constitution")?.content;
  const story = documents.find((document) => document.doc_type === "story_bible")?.content;
  const look = documents.find((document) => document.doc_type === "world_look_bible")?.content;
  const logline = textValue(
    story ?? constitution,
    ["logline", "premise"],
    "Give your film a clear premise, a compelling protagonist, and a world worth exploring."
  );
  const synopsis = textValue(
    story,
    ["synopsis", "one_page_synopsis", "summary"],
    "Your story is still taking shape. Add a synopsis in the Story workspace to give every creative decision a shared foundation."
  );
  const tone = textValue(story, ["tone", "themes"], "Define the emotional language of your film.");
  const visualLook = textValue(
    look,
    ["visual_look", "look", "camera_language"],
    "Define the palette, light, texture, and camera language that make this world yours."
  );
  const latestRevision = Math.max(0, ...documents.map((document) => document.revision));
  const completeDocuments = knowledgeDocuments.filter(([type]) =>
    documents.some((document) => document.doc_type === type)
  ).length;

  return (
    <div className="techlit-brief-layout">
      <article className="techlit-brief-document">
        <header className="techlit-brief-header">
          <div className="techlit-brief-header__eyebrow">
            <span><StudioIcon name="brief" size={15} /> Project brief</span>
            <Badge tone={project.status === "approved" ? "success" : "accent"}>{project.status}</Badge>
          </div>
          <h1>{project.title}</h1>
          <p className="techlit-brief-logline">{logline}</p>
          <div className="techlit-brief-meta">
            <span>Created {new Date(project.created_at).toLocaleDateString()}</span>
            <span><i /> {project.desired_mode} mode</span>
            <span>Revision {latestRevision}</span>
            <Link href={`/p/${project.slug}/story`}>
              Edit brief
              <StudioIcon name="arrow-up-right" size={15} />
            </Link>
          </div>
        </header>

        <figure className="techlit-brief-key-art">
          <img alt={`${project.title} cinematic key art`} src={projectPlaceholder} />
          <div className="techlit-brief-key-art__shade" />
          <figcaption>
            <span>
              <small>Visual direction</small>
              <strong>{textValue(look, ["setting", "era"], "A world waiting to be defined")}</strong>
            </span>
            <Badge tone="accent">Key art</Badge>
          </figcaption>
        </figure>

        <section className="techlit-brief-section">
          <span className="techlit-brief-section__number">01 / The film</span>
          <h2>About the project</h2>
          <p className="techlit-brief-section__lead">{synopsis}</p>
          <dl className="techlit-brief-facts">
            <div>
              <dt>Runtime</dt>
              <dd>{textValue(constitution, ["runtime"], "Not set")}</dd>
            </div>
            <div>
              <dt>Format</dt>
              <dd>{textValue(constitution, ["format"], "Not set")}</dd>
            </div>
            <div>
              <dt>Period</dt>
              <dd>{textValue(constitution ?? look, ["period", "era"], "Not set")}</dd>
            </div>
          </dl>
        </section>

        <section className="techlit-brief-section">
          <span className="techlit-brief-section__number">02 / Creative direction</span>
          <h2>Feeling & visual language</h2>
          <div className="techlit-brief-direction-grid">
            <div>
              <span className="techlit-brief-direction-grid__icon"><StudioIcon name="sparkles" size={19} /></span>
              <h3>Tone & themes</h3>
              <p>{tone}</p>
            </div>
            <div>
              <span className="techlit-brief-direction-grid__icon"><StudioIcon name="image" size={19} /></span>
              <h3>World & look</h3>
              <p>{visualLook}</p>
            </div>
          </div>
        </section>

        <section className="techlit-brief-section techlit-brief-section--documents">
          <div className="techlit-brief-section__heading">
            <div>
              <span className="techlit-brief-section__number">03 / Source of truth</span>
              <h2>Story foundation</h2>
            </div>
            <span>{completeDocuments} of {knowledgeDocuments.length} ready</span>
          </div>
          <div className="techlit-brief-document-list">
            {knowledgeDocuments.map(([type, label], index) => {
              const document = documents.find((item) => item.doc_type === type);
              return (
                <Link href={`/p/${project.slug}/story`} key={type}>
                  <span className="techlit-brief-document-list__index">0{index + 1}</span>
                  <span className="techlit-brief-document-list__icon"><StudioIcon name="story" size={17} /></span>
                  <span className="techlit-brief-document-list__name">
                    <strong>{label}</strong>
                    <small>{document ? `Revision ${document.revision} · ${document.content_hash.slice(0, 10)}` : "Add this knowledge record"}</small>
                  </span>
                  <Badge tone={document?.status === "locked" ? "success" : document ? "accent" : "neutral"}>
                    {document?.status ?? "Missing"}
                  </Badge>
                  <StudioIcon name="arrow-up-right" size={15} />
                </Link>
              );
            })}
          </div>
        </section>

        <footer className="techlit-brief-footer">
          <span><StudioIcon name="review" size={18} /></span>
          <div>
            <strong>One brief. Every frame aligned.</strong>
            <p>These knowledge records guide story, prompts, generation, and continuity across the project.</p>
          </div>
          <Link href={`/p/${project.slug}/shots`}>
            Explore shot cards
            <StudioIcon name="arrow-up-right" size={15} />
          </Link>
        </footer>
      </article>

      <aside className="techlit-brief-rail">
        <section className="techlit-brief-rail__card">
          <span className="techlit-cinema-kicker">Project readiness</span>
          <div className="techlit-brief-progress-title">
            <strong>{Math.round((completeDocuments / knowledgeDocuments.length) * 100)}%</strong>
            <span>Foundation complete</span>
          </div>
          <div
            aria-label={`${completeDocuments} of ${knowledgeDocuments.length} knowledge documents created`}
            aria-valuemax={knowledgeDocuments.length}
            aria-valuemin={0}
            aria-valuenow={completeDocuments}
            className="techlit-brief-progress"
            role="progressbar"
          >
            <span style={{ width: `${(completeDocuments / knowledgeDocuments.length) * 100}%` }} />
          </div>
          <p>Build the knowledge stack before moving into large-scale shot production.</p>
          <Link className="techlit-button techlit-button--primary" href={`/p/${project.slug}/story`}>
            Open Story workspace
            <StudioIcon name="arrow-up-right" size={16} />
          </Link>
        </section>
        <section className="techlit-brief-rail__card techlit-brief-rail__card--quiet">
          <span className="techlit-cinema-kicker">Creative workflow</span>
          <nav aria-label="Project brief quick links">
            <Link href={`/p/${project.slug}/elements`}><StudioIcon name="elements" size={17} /> Elements <StudioIcon name="arrow-up-right" size={14} /></Link>
            <Link href={`/p/${project.slug}/canvas`}><StudioIcon name="canvas" size={17} /> Canvas <StudioIcon name="arrow-up-right" size={14} /></Link>
            <Link href={`/p/${project.slug}/sequence`}><StudioIcon name="sequence" size={17} /> Sequence <StudioIcon name="arrow-up-right" size={14} /></Link>
          </nav>
        </section>
        <div className="techlit-brief-rail__note">
          <span aria-hidden="true" />
          <p><strong>Continuity by design.</strong> Every approved version stays traceable.</p>
        </div>
      </aside>
    </div>
  );
}
