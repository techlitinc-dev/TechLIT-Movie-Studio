import assert from "node:assert/strict";
import { existsSync, readFileSync } from "node:fs";
import test from "node:test";

const root = new URL("../", import.meta.url);

function read(path) {
  return readFileSync(new URL(path, root), "utf8");
}

test("Phase 01 through Phase 03 routes are present", () => {
  const routes = [
    "app/page.tsx",
    "app/image/page.tsx",
    "app/video/page.tsx",
    "app/audio/page.tsx",
    "app/assets/page.tsx",
    "app/settings/page.tsx",
    "app/settings/cloud/page.tsx",
    "app/settings/ops/page.tsx",
    "app/studio/page.tsx",
    "app/p/[projectSlug]/page.tsx",
    "app/p/[projectSlug]/brief/page.tsx",
    "app/p/[projectSlug]/elements/page.tsx",
    "app/p/[projectSlug]/story/page.tsx",
    "app/p/[projectSlug]/shots/page.tsx",
    "app/p/[projectSlug]/sequence/page.tsx",
    "app/p/[projectSlug]/canvas/page.tsx",
    "app/p/[projectSlug]/review/page.tsx",
    "app/p/[projectSlug]/timeline/page.tsx",
    "app/p/[projectSlug]/[...section]/page.tsx",
    "components/layout/MainShell.tsx",
    "components/layout/StudioShell.tsx",
    "components/layout/StudioSwitcher.tsx",
    "components/generators/ImageStudio.tsx",
    "components/generators/VideoStudio.tsx",
    "components/generators/AudioStudio.tsx",
    "components/assets/AssetsWorkspace.tsx",
    "components/cloud/CloudSettingsWorkspace.tsx",
    "components/cloud/OpsWorkspace.tsx",
    "components/studio/ProjectBriefWorkspace.tsx",
    "components/studio/ElementsWorkspace.tsx",
    "components/studio/StoryWorkspace.tsx",
    "components/studio/ShotsWorkspace.tsx",
    "components/studio/SequenceWorkspace.tsx",
    "components/studio/CanvasWorkspace.tsx",
    "components/studio/ReviewWorkspace.tsx",
    "components/studio/TimelineWorkspace.tsx"
  ];
  for (const route of routes) {
    assert.equal(existsSync(new URL(route, root)), true, route);
  }
});

test("design system exposes required accessible primitives and responsive rules", () => {
  const controls = read("../../packages/ui/src/controls.tsx");
  const overlay = read("../../packages/ui/src/overlay.tsx");
  const styles = read("../../packages/ui/src/styles.css");

  assert.match(controls, /role="switch"/);
  assert.match(controls, /role="tablist"/);
  assert.match(controls, /aria-selected=/);
  assert.match(overlay, /aria-modal="true"/);
  assert.match(overlay, /role="dialog"/);
  assert.match(styles, /@media \(max-width: 1439px\)/);
  assert.match(styles, /@media \(max-width: 1023px\)/);
  assert.match(styles, /@media \(max-width: 767px\)/);
  assert.match(styles, /prefers-reduced-motion: reduce/);
  assert.match(styles, /--techlit-accent-text: #111400/);
});

test("model pickers expose only approved media models", () => {
  const composer = read("../../packages/ui/src/composer.tsx");
  assert.match(composer, /"minimax_h3_image"/);
  assert.match(composer, /"gpt_image"/);
  assert.match(composer, /"minimax_h3_ref2va"/);
  assert.match(composer, /"minimax_h3_fl2va"/);
  assert.doesNotMatch(
    composer,
    /Seedance|Kling|Nano Banana|Seedream|Eleven|ByteDance|FLUX|Wan 3|Genjutsu|Katana|Recraft|Ideogram/
  );
});

test("main and cinema shells preserve navigation and mode state semantics", () => {
  const main = read("components/layout/MainShell.tsx");
  const studio = read("components/layout/StudioShell.tsx");
  assert.match(main, /aria-current=\{pathname === item\.href \? "page" : undefined\}/);
  assert.match(studio, /aria-pressed=\{mode === "image"\}/);
  assert.match(studio, /aria-pressed=\{mode === "video"\}/);
  assert.match(studio, /RunPod bii5d425kp/);
  assert.match(main, /StudioSwitcher/);
  assert.match(studio, /StudioSwitcher/);
  const switcher = read("components/layout/StudioSwitcher.tsx");
  assert.match(switcher, /Choose your studio/);
  assert.match(switcher, /Cinema Studio/);
  assert.match(switcher, /aria-current=\{studio\.active/);
});

test("Studio navigation has unique destinations and follows the active project", () => {
  const studio = read("components/layout/StudioShell.tsx");
  const paths = Array.from(studio.matchAll(/path: "([^"]*)"/g), (match) => match[1]);
  assert.equal(new Set(paths).size, paths.length);
  assert.match(studio, /const projectRoot = projectSlug/);
  assert.match(studio, /key=\{href\}/);
  assert.match(studio, /aria-expanded=\{directorOpen\}/);
  assert.match(studio, /const \[directorOpen, setDirectorOpen\] = useState\(false\)/);
});

test("Phase 02 workspaces use API-backed project, asset, and Element flows", () => {
  const home = read("components/studio/CinemaHomeContent.tsx");
  const project = read("components/studio/ProjectWorkspaceContent.tsx");
  const assets = read("components/assets/AssetsWorkspace.tsx");
  const elements = read("components/studio/ElementsWorkspace.tsx");
  const api = read("lib/api.ts");

  for (const source of [home, project, assets, elements]) {
    assert.match(source, /apiFetch/);
    assert.match(source, /DEV_WORKSPACE_ID/);
  }
  assert.match(home, /\/v1\/projects/);
  assert.match(project, /\/v1\/assets/);
  assert.match(project, /\/v1\/elements/);
  assert.match(project, /create-element/);
  assert.match(assets, /bucket=favorites/);
  assert.match(assets, /bucket=trash/);
  assert.match(elements, /element-versions\/\$\{element\.current_version_id\}\/approve/);
  assert.match(api, /X-Dev-Permissions/);
});

test("Phase 03 workspaces expose scoped knowledge and prompt controls", () => {
  const story = read("components/studio/StoryWorkspace.tsx");
  const shots = read("components/studio/ShotsWorkspace.tsx");

  assert.match(story, /\/v1\/projects\/\$\{project\.id\}\/documents/);
  assert.match(story, /\/v1\/knowledge-packs:preview/);
  assert.match(story, /\/v1\/ai\/tasks/);
  assert.match(story, /\/v1\/ai-director\/proposals/);
  assert.match(story, /no side effects until explicitly applied/);
  assert.match(shots, /\/v1\/projects\/\$\{project\.id\}\/shot-cards/);
  assert.match(shots, /prompts\/\$\{lane\}\/compile/);
  assert.match(shots, /\/v1\/prompt-versions\/\$\{selectedPrompt\.id\}/);
  assert.match(shots, /\/v1\/change-sets\/\$\{String\(change\.id\)\}\/apply/);
});

test("Project Brief uses live project knowledge and a focused reading layout", () => {
  const page = read("app/p/[projectSlug]/brief/page.tsx");
  const brief = read("components/studio/ProjectBriefWorkspace.tsx");
  const shell = read("components/layout/StudioShell.tsx");
  assert.match(page, /\/v1\/projects\/\$\{project\.id\}\/documents/);
  assert.match(page, /showDirector=\{false\}/);
  assert.match(brief, /Story foundation/);
  assert.match(brief, /knowledgeDocuments/);
  assert.match(brief, /role="progressbar"/);
  assert.match(shell, /showDirector = true/);
});

test("Generated GPT Image Flare placeholders are wired into media cards", () => {
  const media = read("../../packages/ui/src/media.tsx");
  const helper = read("lib/placeholders.ts");
  const imageStudio = read("components/generators/ImageStudio.tsx");
  const videoStudio = read("components/generators/VideoStudio.tsx");
  const audioStudio = read("components/generators/AudioStudio.tsx");

  assert.match(media, /imageSrc\?: string/);
  assert.match(media, /techlit-media-card__image/);
  assert.match(helper, /\$\{normalized\}-placeholder\.webp/);
  assert.match(helper, /hero-placeholder\.webp/);
  for (const name of [
    "image-placeholder.webp",
    "video-placeholder.webp",
    "audio-placeholder.webp",
    "project-placeholder.webp",
    "hero-placeholder.webp"
  ]) {
    assert.equal(existsSync(new URL(`public/placeholders/${name}`, root)), true, name);
  }
  assert.match(imageStudio, /mediaPlaceholder\("image"\)/);
  assert.match(videoStudio, /mediaPlaceholder\("video"\)/);
  assert.match(audioStudio, /mediaPlaceholder\("audio"\)/);
});

test("Option templates, eras, and presets expose generated visual thumbnails", () => {
  const manifest = JSON.parse(read("lib/option-thumbnails.json"));
  const shell = read("components/layout/StudioShell.tsx");
  const imageStudio = read("components/generators/ImageStudio.tsx");
  const videoStudio = read("components/generators/VideoStudio.tsx");
  const optionPicker = read("components/options/OptionPickerDialog.tsx");

  assert.match(optionPicker, /OptionCard/);
  assert.match(optionPicker, /optionImage\(category, item\.slug\)/);
  assert.match(shell, /activePicker/);
  assert.match(shell, /Camera Setup/);
  assert.match(shell, /Camera Movement/);
  assert.match(imageStudio, /Cast Genre/);
  assert.match(imageStudio, /Cast Era/);
  assert.match(videoStudio, /Video Style Preset/);
  for (const [category, items] of Object.entries(manifest)) {
    assert.ok(items.length >= 4, `${category} should have visual options`);
    for (const item of items) {
      const path = `public/options/${category}/${item.slug}.webp`;
      assert.equal(existsSync(new URL(path, root)), true, path);
    }
  }
});

test("Phase 09 Ops workspace exposes status, usage, backup, and launch checks", () => {
  const ops = read("components/cloud/OpsWorkspace.tsx");
  const workflow = read("../../.github/workflows/ci.yml");
  const packageJson = read("../../package.json");
  assert.match(ops, /\/v1\/ops\/status/);
  assert.match(ops, /\/v1\/ops\/usage/);
  assert.match(ops, /\/v1\/ops\/projects\/\$\{selectedProjectId\}\/backups/);
  assert.match(ops, /\/v1\/ops\/launch-rehearsal/);
  assert.match(workflow, /Enforce approved model boundary/);
  assert.match(packageJson, /policy:models/);
});

test("Phase 08 Review and Timeline workspaces expose finishing APIs", () => {
  const review = read("components/studio/ReviewWorkspace.tsx");
  const timeline = read("components/studio/TimelineWorkspace.tsx");
  assert.match(review, /\/v1\/projects\/\$\{project\.id\}\/review-queue/);
  assert.match(review, /\/v1\/assets\/\$\{selectedAsset\.id\}\/comments/);
  assert.match(review, /\/v1\/assets\/\$\{selectedAsset\.id\}\/decision/);
  assert.match(review, /Outgoing continuity JSON/);
  assert.match(timeline, /\/v1\/projects\/\$\{project\.id\}\/timelines/);
  assert.match(timeline, /\/v1\/timelines\/\$\{selectedTimeline\.id\}\/lock/);
  assert.match(timeline, /\/v1\/timelines\/\$\{selectedTimeline\.id\}\/export/);
  assert.match(timeline, /Non-destructive revisions/);
});

test("Phase 07 Canvas, Sequence, and share controls use project-scoped APIs", () => {
  const canvas = read("components/studio/CanvasWorkspace.tsx");
  const sequence = read("components/studio/SequenceWorkspace.tsx");
  const project = read("components/studio/ProjectWorkspaceContent.tsx");
  assert.match(canvas, /\/v1\/canvas-graphs/);
  assert.match(canvas, /\/v1\/canvas-graphs\/\$\{String\(savedGraph\.id\)\}\/execute/);
  assert.match(canvas, /Allowed models only/);
  assert.match(sequence, /\/v1\/projects\/\$\{project\.id\}\/sequence-status/);
  assert.match(sequence, /\/v1\/projects\/\$\{project\.id\}\/pilot-gate/);
  assert.match(project, /\/v1\/asset-shares/);
  assert.match(project, /Publish approved asset/);
});

test("Phase 06 Video and Audio workspaces use API-backed media operations", () => {
  const video = read("components/generators/VideoStudio.tsx");
  const audio = read("components/generators/AudioStudio.tsx");
  assert.match(video, /\/v1\/assets/);
  assert.match(video, /\/v1\/video\/generations/);
  assert.match(video, /\/v1\/videos\/\$\{selectedVideo\.id\}\/edit/);
  assert.match(video, /\/v1\/videos\/\$\{selectedVideo\.id\}\/extract-audio/);
  assert.match(video, /Motion Control/);
  assert.match(audio, /\/v1\/videos\/\$\{selectedVideo\.id\}\/extract-audio/);
  assert.match(audio, /\/v1\/videos\/\$\{selectedVideo\.id\}\/localize/);
  assert.match(audio, /Approved translated script/);
});

test("Phase 05 Image Studio uses API-backed generation and builders", () => {
  const image = read("components/generators/ImageStudio.tsx");
  assert.match(image, /\/v1\/assets/);
  assert.match(image, /\/v1\/image\/generations/);
  assert.match(image, /\/v1\/cast-builders\/generate/);
  assert.match(image, /\/v1\/location-builders\/generate/);
  assert.match(image, /\/v1\/images\/\$\{selectedAsset\.id\}\/edit/);
  assert.match(image, /Eight structured steps/);
  assert.match(image, /Turn to video/);
});

test("Phase 04 cloud workspace exposes managed RunPod and volume controls", () => {
  const cloud = read("components/cloud/CloudSettingsWorkspace.tsx");
  assert.match(cloud, /Managed RunPod template bii5d425kp/);
  assert.match(cloud, /\/v1\/runpods/);
  assert.match(cloud, /\/v1\/projects\/\$\{selectedProjectId\}\/cloud-session/);
  assert.match(cloud, /\/v1\/cloud-sessions\/\$\{session\.id\}\/reconcile/);
  assert.match(cloud, /\/v1\/workflow-releases/);
  assert.match(cloud, /\/v1\/lora-imports\/\$\{created\.id\}\/download/);
  assert.match(cloud, /20-minute cleanup/);
});
