import { StudioShell } from "@/components/layout/StudioShell";
import { ProjectWorkspaceContent } from "@/components/studio/ProjectWorkspaceContent";

interface ProjectPageProps {
  params: Promise<{ projectSlug: string }>;
}

export default async function ProjectPage({ params }: ProjectPageProps) {
  const { projectSlug } = await params;
  return (
    <StudioShell title={projectSlug === "test-ad" ? "Test Ad" : projectSlug}>
      <ProjectWorkspaceContent slug={projectSlug} />
    </StudioShell>
  );
}
