import { StudioShell } from "@/components/layout/StudioShell";
import { ShotsWorkspace } from "@/components/studio/ShotsWorkspace";

interface ShotsPageProps {
  params: Promise<{ projectSlug: string }>;
}

export default async function ShotsPage({ params }: ShotsPageProps) {
  const { projectSlug } = await params;
  return (
    <StudioShell title={`${projectSlug} · Shots`}>
      <ShotsWorkspace slug={projectSlug} />
    </StudioShell>
  );
}
