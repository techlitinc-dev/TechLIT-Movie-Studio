import { CloudSettingsWorkspace } from "@/components/cloud/CloudSettingsWorkspace";
import { MainShell } from "@/components/layout/MainShell";

export default function SettingsPage() {
  return (
    <MainShell>
      <main className="techlit-page">
        <CloudSettingsWorkspace />
      </main>
    </MainShell>
  );
}
