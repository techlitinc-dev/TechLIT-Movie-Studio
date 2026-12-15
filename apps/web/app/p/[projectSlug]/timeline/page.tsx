import { EmptyState } from "@techlit/ui";
import { TimelineWorkspace } from "@/components/studio/TimelineWorkspace";
import { StudioShell } from "@/components/layout/StudioShell";
import { apiFetch, DEV_WORKSPACE_ID } from "@/lib/api";
import type { Project } from "@/lib/studio-types";

interface TimelinePageProps {
  params: Promise<{ projectSlug: string }>;
}

export default async function TimelinePage({ params }: TimelinePageProps) {
  const { projectSlug } = await params;
  try {
    const project = await apiFetch<Project>(
      `/v1/projects/by-slug/${projectSlug}?workspace_id=${DEV_WORKSPACE_ID}`
    );
    return (
      <StudioShell title={`${project.title} · Timeline`}>
        <TimelineWorkspace project={project} />
      </StudioShell>
    );
  } catch {
    return (
      <StudioShell title={`${projectSlug} · Timeline`}>
        <EmptyState
          description="Create this project from Cinema Studio before opening the timeline."
          title="Project not found"
        />
      </StudioShell>
    );
  }
}
