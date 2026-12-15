import { EmptyState } from "@techlit/ui";
import { StudioShell } from "@/components/layout/StudioShell";

interface ProjectSectionPageProps {
  params: Promise<{ projectSlug: string; section?: string[] }>;
}

export default async function ProjectSectionPage({ params }: ProjectSectionPageProps) {
  const { projectSlug, section } = await params;
  const title = section?.join(" / ") ?? "workspace";
  return (
    <StudioShell title={`${projectSlug} · ${title}`}>
      <EmptyState
        action={<span className="techlit-badge techlit-badge--accent">Phase placeholder</span>}
        description={`The ${title} workspace shell is ready for its phase implementation.`}
        title={title}
      />
    </StudioShell>
  );
}
