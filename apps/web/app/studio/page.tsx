import { StudioShell } from "@/components/layout/StudioShell";
import { CinemaHomeContent } from "@/components/studio/CinemaHomeContent";

export default function StudioPage() {
  return (
    <StudioShell title="Cinema Studio">
      <CinemaHomeContent />
    </StudioShell>
  );
}
