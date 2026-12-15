import { EmptyState } from "@techlit/ui";
import { StudioShell } from "@/components/layout/StudioShell";
import { CanvasWorkspace } from "@/components/studio/CanvasWorkspace";
import { apiFetch, DEV_WORKSPACE_ID } from "@/lib/api";
import type { Project } from "@/lib/studio-types";

interface CanvasPageProps {
  params: Promise<{ projectSlug: string }>;
}

export default async function CanvasPage({ params }: CanvasPageProps) {
  const { projectSlug } = await params;
  try {
    const project = await apiFetch<Project>(
      `/v1/projects/by-slug/${projectSlug}?workspace_id=${DEV_WORKSPACE_ID}`
    );
    return (
      <StudioShell title={`${project.title} · Canvas`}>
        <CanvasWorkspace project={project} />
      </StudioShell>
    );
  } catch {
    return (
      <StudioShell title={`${projectSlug} · Canvas`}>
        <EmptyState
          description="Create this project from Cinema Studio before running a Canvas graph."
          title="Project not found"
        />
      </StudioShell>
    );
  }
}
