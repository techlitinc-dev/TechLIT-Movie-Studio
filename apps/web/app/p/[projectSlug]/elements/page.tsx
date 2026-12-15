import { StudioShell } from "@/components/layout/StudioShell";
import { ElementsWorkspace } from "@/components/studio/ElementsWorkspace";

interface ElementsPageProps {
  params: Promise<{ projectSlug: string }>;
}

export default async function ElementsPage({ params }: ElementsPageProps) {
  const { projectSlug } = await params;
  return (
    <StudioShell title={`${projectSlug} · Elements`}>
      <ElementsWorkspace slug={projectSlug} />
    </StudioShell>
  );
}
