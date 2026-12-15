# Phase 07 — Cinema Studio and Canvas

## Objective

Integrate the studios into a project-scoped filmmaking workspace with a unified composer, reliable `@Element` binding, visual node workflows, sequence production, and the early pilot-scene gate.

## Dependencies

- Phases 00–06.
- Project shell, Elements, story/breakdown, image/video providers, and durable jobs.
- Approved H3 Image, GPT Image, Ref2VA, and FL2VA workflow releases.

## Deliverables

- Cinema project asset workspace with Image/Video composer.
- Director controls and inline Element autocomplete.
- Node-based Canvas with safe execution and versioned graphs.
- AI Director integration with structured change previews.
- Sequence batching, continuity gates, and pilot-scene workflow.
- Optimistic generation feed and reproducible recreate/rerun actions.

## 1. Build the project workspace

Follow screenshots `27`–`29` and `46`:

- Cinema home lists projects, generations, Elements, and favorites.
- New Project creates a private local-mode project.
- Project sidebar contains Brief, Story, Shots, Settings, Elements, Tools, Folders, All Assets, Trash, and cloud status.
- Top toolbar contains Filter, View, capability indicator, Upload, Share, and Publish.
- Main area contains the asset grid and actionable empty state.
- Bottom-left switch selects Image or Video.
- Bottom-center composer persists per project and mode.
- Inspector opens the same asset detail component used by standalone studios.

Project state survives refresh and app-shell switching. Deep links support `?preview=<asset-uuid>`, `?elements=1`, and `?canvas=<graph-id>` while authorization remains server-side.

## 2. Implement director controls

Place pills above the composer:

- Genre.
- Style.
- Camera.
- Lighting.
- Era/Period when an override is allowed.

Each pill opens a focused dialog:

- Genre/Style uses approved project presets and visual cards.
- Camera has Setup and Movement tabs, capture register, lens character, aperture intent, FOV, camera height/distance/side, and operator motion.
- Lighting provides source, direction, color, brightness, softness, position, exposure priority, and saved presets.
- Era inherits the Constitution; overrides require a change preview and affected-record warning.

The compiler receives structured controls. Do not paste arbitrary UI labels into a prompt when a model requires different language.

## 3. Implement `@Element` composition

Follow `41_cinema_video_at_mentions.jpg` and `42_cinema_video_prompt_elements.jpg`.

Typing `@` opens an adjacent autocomplete anchored to the caret:

- Search name, handle, category, state, and folder.
- Show thumbnail, display name, handle, version, and rights/approval state.
- Arrow keys navigate; Enter/Tab selects; Escape closes.
- Only current-project or explicitly shared Elements appear.

Selection inserts an inline token with a stable ElementVersion ID and adds reference thumbnails above the prompt. The underlying document stores structured tokens, not plain text alone:

```json
{
  "type": "element",
  "element_id": "uuid",
  "element_version_id": "uuid",
  "handle": "@char_CB_Kel_v9",
  "reference_role": "identity"
}
```

On compile:

1. Re-resolve every token to its pinned version.
2. Detect deleted, stale, duplicate, inactive, or rights-blocked Elements.
3. Ask for reference roles where ambiguous.
4. Build the ordered image/video/audio reference manifest.
5. Translate handles to H3 connection tags in connection order.
6. Remove unused tags and media.
7. Validate the reference budget and current-shot visibility.
8. Display the final reference mapping before approval.

Enhancement can rewrite prose only inside allowed spans. It cannot add/remove tokens, change exact dialogue, or reorder references without a new reviewed diff.

## 4. Implement the unified composer

### Image mode

- Task selector: General Image, Cast Builder, Location Builder, Prop, Keyframe, or Edit.
- Approved routes: H3 Image and GPT Image.
- Controls derive from capability schema.
- Cast/Location actions open their dedicated builders.

### Video mode

- Task selector: Ref2VA Shot, FL2VA Keyframes, Motion, Dialogue, or Edit.
- Controls include aspect/output profile, duration/frame grid, candidate count, native sound, and cost estimate.
- Shot selector links the composer to a shot card; unlinked input creates a draft shot.

Generate behavior:

1. Validate and compile the draft.
2. Show prompt/reference/cost summary.
3. Require approval when rights, material prompt changes, or cloud spend are involved.
4. Create an idempotent generation request.
5. Insert a Processing card immediately with Cancel.
6. Stream job progress and replace the card with committed candidates.
7. In local mode, mark self-hosted jobs `waiting_for_cloud` without creating a Pod.

## 5. Build the visual Canvas

Use a typed directed acyclic graph for each executable workflow. Allow free-form note/group nodes outside the execution graph.

Node catalog:

- Project Constitution, Story Bible, and World/Look inputs.
- Element and Asset inputs.
- Shot Card and Acting Adaptation.
- Image Prompt, Video Prompt, and Audit.
- H3 Image and GPT Image operations.
- Ref2VA and FL2VA operations.
- FFmpeg Post-process.
- Review/Approval.
- Output/Delivery.

Each node has a typed input/output schema, provider capability requirements, policy, cost estimate, and release version. Edges validate media/data compatibility before connection.

Canvas features:

- Pan, zoom, minimap, multi-select, alignment, groups, notes, search, and keyboard shortcuts.
- Drag an Element/Asset from the library to create an input node.
- Send to Canvas from any asset inspector.
- Validate graph and highlight missing inputs, stale references, rights issues, cycles, and unsupported controls.
- Run from a selected node with explicit downstream scope and cost summary.
- Cache successful nodes by graph version, input hashes, prompt, workflow, parameters, and model release.
- Save graph revisions immutably after execution; rerunning uses the exact release or an explicitly reviewed migration.

The Canvas never accepts arbitrary executable code or raw ComfyUI graphs from the browser. Execution compiles to the approved server-side workflow registry.

## 6. Integrate AI Director and Chat

The sidebar tools share the scoped knowledge-pack system:

- Chat answers questions and proposes changes.
- AI Director builds a plan from brief through pilot and production.
- Proposals appear as structured cards with impacted records, reference changes, estimated cost, and Apply/Reject.
- Applying a proposal writes a new revision and ChangeSet.
- Generation, cloud switching, publishing, deletion, and locked-record edits require separate explicit actions.

Useful Director commands:

- `Find missing assets for this sequence`.
- `Create shot cards for S045`.
- `Check continuity across this sequence`.
- `Build a pilot scene using the pinned workflows`.
- `Patch only the failed lighting section`.
- `Estimate the remaining sequence budget`.

## 7. Implement sequence production and the pilot gate

Production order follows sequences rather than script order. A sequence targets approximately 15–25 finished minutes for long-form planning, but a pilot is one representative scene.

Sequence dashboard shows:

- Story/script lock.
- Asset completeness and rights.
- Shot-card completion.
- Reference-budget validation.
- Continuity status.
- Prompt audit status.
- Estimated and actual cost.
- Accepted takes and remaining shots.

Pilot-scene checklist:

1. Select a scene that exercises identity, location, props, motion, acting, dialogue, and native audio.
2. Complete all required Bibles and Elements.
3. Produce H3 Image/GPT Image assets and keyframes.
4. Generate Ref2VA and, if needed, FL2VA shots through a real cloud session.
5. Review, edit, mix, caption, and export the scene.
6. Measure cold/warm latency, memory, failure rate, candidate acceptance, and cost.
7. Record model-specific prompt lessons and update qualified workflow/prompt releases.
8. Obtain pilot approval before enabling sequence batch production.

## 8. Implement sharing and publishing

- Share selected assets, a scene, or a read-only project review link.
- Scope permissions and expiry; include watermark/proxy-only options.
- Publish only approved derivatives and metadata after rights/review checks.
- Public cards omit secrets, private prompts, internal paths, provider credentials, and unauthorized likeness information.
- Unpublish revokes public access while preserving project history.

## Acceptance gate

- [ ] A user can create a project, compose an image/video shot, attach Elements, and inspect outputs without leaving the project shell.
- [ ] Inline tokens, reference tray, compiled manifest, and generated provenance always identify the same ElementVersions.
- [ ] Enhancement cannot alter exact dialogue or Element bindings silently.
- [ ] Canvas rejects cycles, unknown models, missing rights, stale inputs, and unsupported edges before execution.
- [ ] Canvas reruns reproduce cached outputs or explicitly identify changed inputs.
- [ ] Local self-hosted submissions wait for cloud and create no Pod.
- [ ] A full pilot scene can be generated, reviewed, edited, and exported before batch production unlocks.
- [ ] Sequence dashboards expose missing assets, stale changes, continuity blockers, and cost before generation.
- [ ] Sharing and publishing enforce project rights and expose only selected derivatives.
