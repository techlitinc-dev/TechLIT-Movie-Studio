import { EmptyState } from "@techlit/ui";
import { StudioShell } from "@/components/layout/StudioShell";
import { ProjectBriefWorkspace } from "@/components/studio/ProjectBriefWorkspace";
import { apiFetch, DEV_WORKSPACE_ID } from "@/lib/api";
import type { Project, StoryDocument } from "@/lib/studio-types";

interface ProjectBriefPageProps {
  params: Promise<{ projectSlug: string }>;
}

export default async function ProjectBriefPage({ params }: ProjectBriefPageProps) {
  const { projectSlug } = await params;
  try {
    const project = await apiFetch<Project>(
      `/v1/projects/by-slug/${projectSlug}?workspace_id=${DEV_WORKSPACE_ID}`
    );
    const documents = await apiFetch<StoryDocument[]>(`/v1/projects/${project.id}/documents`);
    return (
      <StudioShell showDirector={false} title={`${project.title} · Project Brief`}>
        <ProjectBriefWorkspace documents={documents} project={project} />
      </StudioShell>
    );
  } catch {
    return (
      <StudioShell showDirector={false} title={`${projectSlug} · Project Brief`}>
        <EmptyState
          description="Create this project from Cinema Studio before opening its project brief."
          title="Project not found"
        />
      </StudioShell>
    );
  }
}
