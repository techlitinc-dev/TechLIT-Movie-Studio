import { AssetsWorkspace } from "@/components/assets/AssetsWorkspace";
import { MainShell } from "@/components/layout/MainShell";

export default function AssetsPage() {
  return (
    <MainShell>
      <main className="techlit-page">
        <AssetsWorkspace />
      </main>
    </MainShell>
  );
}
