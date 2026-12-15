# Phase 01 — Design system and application shells

## Objective

Build the shared visual language and two responsive application shells shown in the design references: a global generator shell and a project-scoped Cinema Studio shell.

## Dependencies

- Phase 00 web app, UI package, routing, and CI.
- `higgsfield.md` and all images in `screenshots/` as behavior/layout references.
- Approved routes and model boundary from the phase index.

## Design analysis

The references use a dense, media-first dark interface:

- Near-black page background with slightly raised charcoal panels.
- Thin low-contrast borders and restrained shadows.
- White primary text and muted gray secondary text.
- Acid-lime primary actions, active controls, progress, and selected outlines.
- Small magenta/lime status badges used sparingly.
- Large condensed uppercase headings for empty states and hero areas; compact sans-serif controls for work areas.
- Media grids occupy most of the canvas. Generation controls float at the bottom or sit in a fixed left rail.
- Detail views use a large preview with a right inspector containing `Info`, `Edit`, and `Comments`.
- Cinema Studio adds a persistent left project sidebar, top asset toolbar, bottom composer, and image/video mode switch.

Use these patterns as design guidance, not third-party branding or model catalogs.

## Deliverables

- Design tokens and accessible component library.
- Main shell with global navigation and utility cluster.
- Cinema home and project shell.
- Responsive media grids, composer, control rail, modal, drawer, inspector, toast, menu, and empty state.
- Keyboard interaction and visual regression coverage.

## 1. Define design tokens

Create tokens rather than hard-coded component colors. Initial values approximated from the screenshots:

```css
:root {
  --color-bg: #0d0f10;
  --color-surface-1: #141617;
  --color-surface-2: #1c1f21;
  --color-surface-3: #272a2d;
  --color-border: #303336;
  --color-text: #f4f5f2;
  --color-text-muted: #a2a6a8;
  --color-accent: #d7ff38;
  --color-accent-text: #111400;
  --color-badge: #ee2aa8;
  --color-success: #74d99a;
  --color-warning: #f4bd57;
  --color-danger: #ff6b73;
  --radius-sm: 8px;
  --radius-md: 12px;
  --radius-lg: 18px;
  --space-unit: 4px;
  --control-height: 40px;
  --header-height: 56px;
  --sidebar-width: 232px;
  --inspector-width: 392px;
}
```

Verify text and control contrast with automated checks. Use black text on lime buttons. Do not communicate status through color alone.

Typography:

- Use one licensed UI sans-serif with weights 400, 500, 600, and 700.
- Use an optional condensed display face only for short page/empty-state headlines.
- Default body 14 px/20 px; compact labels 12 px/16 px; page titles 24–32 px; hero headings responsive.
- Use tabular numerals for cost, duration, timecode, and counts.

## 2. Build shared primitives

Implement in `packages/ui`:

- `Button`, `IconButton`, `Badge`, `Chip`, `Tabs`, `Switch`, `Slider`, `Stepper`, and `Select`.
- `Textarea` with auto-grow and bounded internal scrolling.
- `Dialog`, `Drawer`, `Popover`, `ContextMenu`, `Tooltip`, and `Toast`.
- `MediaCard`, `MediaGrid`, `ProcessingCard`, `MediaSkeleton`, and `EmptyState`.
- `ReferenceTray`, `ReferenceTile`, `ElementToken`, and `UploadDropzone`.
- `Composer`, `ControlPill`, `CostEstimate`, and `GenerateButton`.
- `Inspector` with `Info`, `Edit`, and `Comments` tabs.
- `VideoPlayer`, `AudioWaveform`, `ProgressBar`, and `FullscreenButton`.
- `CloudModeBadge` and `BudgetMeter`.

Every dialog traps focus, closes with Escape where safe, restores focus to its trigger, and has an accessible title. Async operations have text status for screen readers.

## 3. Implement the main application shell

Reference screenshots `03`–`26` and `47`–`48`.

### Header

- Brand links to workspace home.
- Primary items: `Home`, `Image`, `Video`, `Audio`, and `Cinema Studio`.
- Utilities: search, Jobs, Assets, workspace budget/usage, notifications, and profile.
- Image/Video/Audio dropdowns link to task modes, not external model pages.
- Header remains 56 px high on desktop and collapses into a menu on narrow screens.

### Workspace home

- Quick-launch cards for Image, Video, Dialogue/Audio, and Cinema Studio.
- Recent projects and recent generations.
- One dismissible educational banner stored per user.
- Optional editorial showcase contains only workspace-owned published content.

### Profile and usage menu

- Avatar, workspace, role, and current plan if billing exists.
- `Members`, `Manage account`, `Providers`, `Usage`, `Audit log`, language, and sign out.
- Usage panel shows currency, GPU seconds, hosted API charges, storage, and remaining budget.
- A segmented budget bar has a textual percentage and threshold warnings.

## 4. Implement generator layouts

### Image Studio

Follow `09_create_image_workspace.jpg`:

- Full-width media history beneath the header.
- Filter and view controls at top right.
- Centered floating bottom composer with reference tray above the textarea.
- Controls: upload, Elements, approved image route, aspect ratio, quality, size, candidate count, and cost estimate.
- Lime Generate button stays anchored at the composer's right edge.

### Video Studio

Follow `17`–`23`:

- Left rail approximately 360–400 px with `Create`, `Edit`, and `Motion` tabs.
- Right panel with `History` and `How it works`.
- Preset card, start/end frame slots, multi-shot toggle, prompt, enhancement, sound, Elements, route, duration, size, and Generate.
- Result player uses a large preview and a metadata/inspector column.

### Audio workspace

Follow `24`–`26` visually:

- Left rail for `Dialogue`, `Voice Reference`, and `Localization`.
- Script, authorized voice references, fixed voice details, batch, and advanced editorial controls.
- Right history with playable waveform cards.
- Generate actions use Ref2VA for generated voice/video; extraction and mix operations identify themselves as editorial jobs.

## 5. Implement Cinema Studio shells

Reference `27`–`32`, `41`, and `46`.

### Cinema home

- Collapsible sidebar with `Home`, `My generations`, `My elements`, `My favorites`, and `Projects`.
- Project search, sort, and `New project`.
- Central recent-project showcase and quick composer that creates a draft shot after project selection.
- New Project dialog: title, private/shared visibility, optional team, and Create.
- App switcher returns to the main shell without losing draft state.

### Project shell

Follow `29_cinema_project_workspace.jpg`:

- Left sidebar: Back, project switcher, Project Brief, Story, Shots, Settings, Elements, Tools, Folders, All Assets, Trash, and cloud status.
- Tools: Canvas, Chat, AI Director, Review, and Timeline.
- Top toolbar: project title, Filter, View, route/capability indicator, Upload, Share, and Publish.
- Main area: asset grid with an actionable empty state.
- Bottom-left Image/Video switch.
- Bottom-center composer with director pills above it: Genre, Style, Camera, and Lighting.
- Inspector opens at right and reduces preview width on large screens; it becomes a full-screen drawer on small screens.

## 6. Responsive and accessibility behavior

- At 1440 px and above, show full navigation, sidebar, and inspector.
- Between 1024–1439 px, collapse secondary navigation and allow the project sidebar to collapse to icons.
- Below 1024 px, use drawers for sidebars and stack inspector content below previews.
- Below 768 px, support project review, uploads, comments, and simple generation. Present the full Canvas/timeline as desktop-optimized with a clear capability message.
- Preserve 44 × 44 px touch targets for primary controls where space permits.
- Support keyboard navigation, visible focus, reduced motion, captions, and waveform alternatives.
- Save composer drafts locally and reconcile them with the server after refresh.

## 7. Implementation sequence

1. Add tokens and primitives with Storybook or an equivalent isolated component viewer.
2. Add main shell and route-level loading/error/not-found states.
3. Add generator layout components using mock capability schemas and jobs.
4. Add Cinema home, New Project, and project shell.
5. Add responsive inspector, modal, drawer, and composer behavior.
6. Add visual tests using representative reference compositions, excluding source logos and catalogs.
7. Run accessibility scans and keyboard-only manual tests.

## Acceptance gate

- [ ] Main and Cinema shells match the reference layout hierarchy at 1920×1080 and 1440×900.
- [ ] Layout remains usable at 1280×720 and 390×844 without obscuring the Generate action.
- [ ] Image, Video, Audio, Assets, Cinema home, and project routes render with mock data.
- [ ] Model selectors display only H3 Image, GPT Image, Ref2VA, or FL2VA where modality-appropriate.
- [ ] Dialogs, menus, composer, player, and inspector are keyboard accessible.
- [ ] Automated accessibility checks report no serious violations; lime buttons meet contrast requirements.
- [ ] Visual regression tests cover composer, processing card, inspector, Cast/Location dialog shells, and empty states.
- [ ] Refresh preserves the selected project, shell mode, and unsent composer draft.
