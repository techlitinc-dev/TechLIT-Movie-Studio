import { OpsWorkspace } from "@/components/cloud/OpsWorkspace";
import { MainShell } from "@/components/layout/MainShell";

export default function OpsSettingsPage() {
  return (
    <MainShell>
      <main className="techlit-page">
        <OpsWorkspace />
      </main>
    </MainShell>
  );
}
