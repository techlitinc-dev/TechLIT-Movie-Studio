import { EmptyState } from "@techlit/ui";
import { StudioShell } from "@/components/layout/StudioShell";
import { SequenceWorkspace } from "@/components/studio/SequenceWorkspace";
import { apiFetch, DEV_WORKSPACE_ID } from "@/lib/api";
import type { Project } from "@/lib/studio-types";

interface SequencePageProps {
  params: Promise<{ projectSlug: string }>;
}

export default async function SequencePage({ params }: SequencePageProps) {
  const { projectSlug } = await params;
  try {
    const project = await apiFetch<Project>(
      `/v1/projects/by-slug/${projectSlug}?workspace_id=${DEV_WORKSPACE_ID}`
    );
    return (
      <StudioShell title={`${project.title} · Sequence`}>
        <SequenceWorkspace project={project} />
      </StudioShell>
    );
  } catch {
    return (
      <StudioShell title={`${projectSlug} · Sequence`}>
        <EmptyState
          description="Create this project from Cinema Studio before opening sequence production."
          title="Project not found"
        />
      </StudioShell>
    );
  }
}
