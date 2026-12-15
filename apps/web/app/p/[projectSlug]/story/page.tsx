import { StudioShell } from "@/components/layout/StudioShell";
import { StoryWorkspace } from "@/components/studio/StoryWorkspace";

interface StoryPageProps {
  params: Promise<{ projectSlug: string }>;
}

export default async function StoryPage({ params }: StoryPageProps) {
  const { projectSlug } = await params;
  return (
    <StudioShell title={`${projectSlug} · Story`}>
      <StoryWorkspace slug={projectSlug} />
    </StudioShell>
  );
}
