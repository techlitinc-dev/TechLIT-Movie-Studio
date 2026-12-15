import { EmptyState } from "@techlit/ui";
import { ReviewWorkspace } from "@/components/studio/ReviewWorkspace";
import { StudioShell } from "@/components/layout/StudioShell";
import { apiFetch, DEV_WORKSPACE_ID } from "@/lib/api";
import type { Project } from "@/lib/studio-types";

interface ReviewPageProps {
  params: Promise<{ projectSlug: string }>;
}

export default async function ReviewPage({ params }: ReviewPageProps) {
  const { projectSlug } = await params;
  try {
    const project = await apiFetch<Project>(
      `/v1/projects/by-slug/${projectSlug}?workspace_id=${DEV_WORKSPACE_ID}`
    );
    return (
      <StudioShell title={`${project.title} · Review`}>
        <ReviewWorkspace project={project} />
      </StudioShell>
    );
  } catch {
    return (
      <StudioShell title={`${projectSlug} · Review`}>
        <EmptyState
          description="Create this project from Cinema Studio before opening review."
          title="Project not found"
        />
      </StudioShell>
    );
  }
}
