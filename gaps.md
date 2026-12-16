# TechLIT Movie Studio — Reference Gap Analysis

## Scope

This audit compares the current implementation with all documentation in `ref/`:

- `ref/ACTING SKILL.md`
- `ref/CINEDANCE HIGGSFIELD SKILL.md`
- `ref/LIRA SKILL.md`
- `ref/sampleHigsfirld.pdf`, including its page diagrams
- `ref/sampleHigsfirld2.pdf`, including the Elements and New Element diagrams

LIRA's Soul/NBP/Seedream provider routing is treated as superseded by the project's approved H3/GPT model boundary. Its prompt-authoring rules still apply. CINEDANCE and Acting are treated as model-agnostic authoring and quality-control systems.

## Executive summary

The application has broad workflow coverage and useful production foundations, but several core requirements stop at UI state, prompt templates, or simulated providers. The highest-risk gap is the absence of an enforced path from versioned project knowledge to a finished, audited, approved prompt and then to real generation.

## Existing foundations

The following capabilities are already present and should be retained:

- Strict H3/GPT media-model allowlisting.
- Separate image, video, and acting compiler functions.
- Versioned Assets and Elements with content hashes.
- Parent links for Element versions and immutability after approval.
- Versioned prompt records and section-level prompt patching.
- Story documents with revisions and content hashes.
- Knowledge-pack record hashes and partial scene/cast filtering.
- Timecoded review comments and creative decisions.
- Non-destructive timeline revisions, picture lock, and delivery manifests.
- Explicit local/cloud execution controls.
- Visual option pickers for genre, era, style, camera, lens, motion, and lighting.

## P0 — Critical gaps

### 1. AI Director is not connected to generation

The global composer's `onSubmit` is a no-op. Genre, era, lens, motion, lighting, model, and batch selections remain local React state and never reach an API. References are fixed mock entries rather than selections from the active project.

Evidence:

- `apps/web/components/layout/StudioShell.tsx:74`
- `apps/web/components/layout/StudioShell.tsx:290`
- `apps/web/components/layout/StudioShell.tsx:315`

The reference's inline `@` autocomplete and selective Element binding are also absent. The shared Composer is currently a textarea with a reference tray.

Evidence: `packages/ui/src/composer.tsx:67`.

Required outcome:

- Submit a real project-scoped generation request.
- Populate references from the active project.
- Support inline `@` search, selection, insertion, and removal.
- Pass all structured creative parameters into compilation and the job manifest.
- Disable or explain generation when project, rights, references, audit, or execution requirements are incomplete.

### 2. Prompt compilers produce instructions rather than finished prompts

The Python compiler emits instructions such as "Name concrete materials", "Describe operator behavior", and "Paste the fixed voice prompt". It does not resolve the Look Bible, character profiles, active references, voice text, spatial layout, or lighting into final model-ready prose.

The video compiler also inserts production identifiers into `SCENE CONTEXT`, contrary to CINEDANCE's context-isolation rules.

Evidence:

- `apps/api/src/techlit_api/story_service.py:428`
- `apps/api/src/techlit_api/story_service.py:448`
- `apps/api/src/techlit_api/story_service.py:486`

The shared TypeScript compiler remains an unimplemented stub.

Evidence: `packages/prompt-compiler/src/index.ts:25`.

Required outcome:

- Compile actual approved record content instead of instructions to a future writer.
- Keep image, video, and acting lanes isolated.
- Omit UI-controlled settings from prompt prose.
- Remove production identifiers, previous-scene language, and unused references.
- Include only current-shot characters, locations, props, states, and voice where required.
- Store the exact source record IDs, revisions, hashes, and inclusion reasons with the compiled prompt.

### 3. Generation bypasses compiled and audited prompts

Image and Video Studio send raw text directly to generation endpoints. Their request schemas have no `prompt_version_id`, knowledge-pack hash, shot-card hash, or required audit decision.

Evidence:

- `apps/web/components/generators/VideoStudio.tsx:64`
- `apps/api/src/techlit_api/video_service.py:156`
- `apps/api/src/techlit_api/image_service.py:99`
- `apps/api/src/techlit_api/schemas.py:406`
- `apps/api/src/techlit_api/schemas.py:443`

A failed, stale, or unapproved prompt can therefore be sent to a model.

Required outcome:

- Generate from an immutable approved PromptVersion.
- Verify that the prompt's source hash matches the current ShotCard.
- Reject failed audits, stale prompts, missing references, and rights blockers before provider dispatch.
- Record the prompt, knowledge pack, model, workflow, references, parameters, and seed in the generation manifest.

### 4. The auditor checks formatting rather than creative correctness

The auditor verifies required headings and one first-frame phrase. It does not detect:

- Stale or unused `@tags`.
- Missing body orientation, gaze targets, or landmark proximity.
- Content/FOV mismatch or lens drift.
- Contradictory timing or dialogue.
- Camera, wardrobe, or color leakage into acting.
- Missing objectives, obstacles, stakes, tactics, or visible beat changes.
- Prompt bloat or project banned words.
- Missing reference manifests or unregistered handles.

Evidence: `apps/api/src/techlit_api/story_service.py:574`.

This covers only a small fraction of CINEDANCE's silent QA and the Acting pre-send checklist.

Required outcome:

- Add deterministic validators for structure, handles, parameters, banned words, timing, and lane isolation.
- Add model-assisted review for blocking, acting quality, physical feasibility, and continuity.
- Return section-specific findings suitable for the existing patch workflow.
- Require a passing audit before generation approval.

### 5. Real generation is not wired into the running application

The running application constructs story, image, and video services without production adapters. Their defaults return canned JSON or synthetic media bytes. ComfyUI and RunPod also default to fake gateways.

Evidence:

- `apps/api/src/techlit_api/main.py:49`
- `apps/api/src/techlit_api/story_service.py:105`
- `apps/api/src/techlit_api/image_service.py:23`
- `apps/api/src/techlit_api/video_service.py:38`
- `apps/api/src/techlit_api/execution_service.py:35`
- `apps/api/src/techlit_api/services.py:174`

The pilot gate only changes project status after checklist validation; it never runs a pilot on pinned models.

Evidence: `apps/api/src/techlit_api/canvas_service.py:412`.

Required outcome:

- Select real adapters explicitly from validated environment configuration.
- Keep fake providers confined to tests and an unmistakable offline-demo mode.
- Verify model weights and workflow releases before execution.
- Run an actual pilot on pinned models before marking a project pilot-ready.
- Preserve real provider request IDs, outputs, errors, and retry state.

## P1 — Production-workflow gaps

### 6. Acting has no persistent character or voice source of truth

Element records support descriptors and states, but no structured acting master profile, fixed voice prompt, accent conditions, triggered tics, mask/crack, or eye-life profile. The acting compiler cannot rewrite the master for the current shot or insert voice verbatim because it never loads either.

Evidence:

- `apps/api/src/techlit_api/models.py:322`
- `apps/api/src/techlit_api/models.py:346`
- `apps/api/src/techlit_api/story_service.py:486`

This misses the central requirements in `ACTING SKILL.md`: permanent master profile, scene-specific adaptation, and immutable voice identity.

Required outcome:

- Add versioned acting master profiles and separate fixed voice records.
- Store objective, obstacle, stakes, tactics, beats, subtext, listening, business, proxemics, status, eye life, and state continuity.
- Adapt only acting behavior per shot.
- Insert voice verbatim only when the character speaks.
- Audit for observable behavior and prohibit camera, wardrobe, and color instructions in the acting lane.

### 7. Shot cards accept incomplete and unregistered content

The four JSON groups exist, but creation performs no required-field or reference validation. A manually created shot can contain empty material, direction, camera, and edit data.

Evidence:

- `apps/api/src/techlit_api/story_service.py:337`
- `apps/api/src/techlit_api/schemas.py:270`

The UI omits INT/EXT, time, state variants, props, duration, complexity, obstacle/stakes, subtext, blocking, acting adaptation, camera angle, and next-shot hook.

Evidence: `apps/web/components/studio/ShotsWorkspace.tsx:23`.

Registered-handle validation exists only for AI breakdown output, not manual shot creation.

Evidence: `apps/api/src/techlit_api/story_service.py:303`.

Required outcome:

- Replace free-form JSON input with typed, validated shot contracts.
- Require the reference's Material, Direction, Camera, and Edit fields.
- Validate active Elements and state versions on every create and patch.
- Show missing goals and assets before compilation or generation.

### 8. Knowledge packs are only partially scoped

Record hashing and scene filtering exist, but image and video tasks receive the complete Cast Bible. Token estimates are calculated without enforcing a byte/token budget. Registry indexes do not expand only selected records, and generation manifests do not preserve knowledge-pack provenance.

Evidence:

- `apps/api/src/techlit_api/story_service.py:155`
- `apps/api/src/techlit_api/story_service.py:205`

Required outcome:

- Filter Cast Bible records to active characters for image, video, and acting tasks.
- Enforce per-pack and per-record byte/token budgets.
- Load registry summaries by default and expand only selected records and media.
- Record the pack hash and all source revisions in the resulting job manifest.
- Use the same immutable pack for compilation, audit, and generation.

### 9. Rights authorization can be bypassed

Upload screens mark assets as approved without collecting authorization. Generated assets are automatically rights-approved. Reference validation rejects only `blocked`; `unknown` rights still pass. Element creation does not require a rights record or real-person authorization.

Evidence:

- `apps/web/components/studio/ProjectWorkspaceContent.tsx:66`
- `apps/api/src/techlit_api/image_service.py:80`
- `apps/api/src/techlit_api/video_service.py:140`
- `apps/api/src/techlit_api/studio_service.py:438`
- `apps/api/src/techlit_api/studio_service.py:637`

Required outcome:

- Default uploaded assets to `unknown` or `pending` until authorization is recorded.
- Require rights holder, permitted scope, territory, expiration, and supporting evidence where applicable.
- Require explicit real-person likeness and voice authorization before creation or generation.
- Reject unknown and blocked rights for generation, sharing, publishing, and delivery.

### 10. Canvas is only partially the asset source of truth

Canvas validates explicit Asset and Element nodes, but media nodes can generate from raw prompts without any asset input. The default graph does exactly that. Shots and direct generator routes do not require assets to be present on the project Canvas.

Evidence:

- `apps/api/src/techlit_api/canvas_service.py:72`
- `apps/api/src/techlit_api/canvas_service.py:272`
- `apps/web/components/studio/CanvasWorkspace.tsx:12`

The Canvas UI is a JSON editor rather than the visual node-based asset workflow shown in the references.

Required outcome:

- Require registered, approved asset versions for every reference-dependent generation.
- Bind prompt nodes to immutable shot and knowledge-pack revisions.
- Add visual nodes, edges, asset pickers, inspectors, validation messages, and execution states.
- Apply the same registration rules to manual shots, direct generators, AI breakdowns, and Canvas execution.

## P2 — UI and asset-management gaps

### 11. Film-setup controls are incomplete

Visual pickers exist for genre, era, style, camera, lens, six motion presets, and six lighting presets. Missing capabilities include:

- Tempo control.
- Aperture control.
- Global color-palette picker.
- Custom multi-light editor with direction, brightness, and diffusion.
- Rack focus, POV, tracking, pedestal, drone, slider, whip pan, and zoom variants.
- Project-level defaults and shot-level overrides.

Evidence: `apps/web/lib/option-thumbnails.json:51`.

Location Builder has palette fields, but those values are stored in the manifest and are not incorporated into the generation prompt.

Evidence: `apps/api/src/techlit_api/image_service.py:200`.

Required outcome:

- Add the missing structured controls and custom editors.
- Persist project defaults and shot overrides.
- Compile selected values into the appropriate lane while keeping platform parameters out of prose.

### 12. Elements exposes only a small part of its backend

The backend supports performer, status, custom properties, folders, parent versions, states, and media roles. The UI exposes only category, source asset, name, descriptor, and version.

Missing reference workflows include:

- Character, Location, and Prop filter tabs.
- Import and CSV export.
- Performer, status, custom-property, and folder editing.
- Drag-and-drop multi-image references.
- Version and variant creation from an existing Element.
- Lead, antagonist, supporting, minor, and crowd character groups.
- Vehicle, weapon, tool, clothing, technique, animal, and object groups.
- Act/scene location organization.

Evidence:

- `apps/api/src/techlit_api/models.py:322`
- `apps/web/components/studio/ElementsWorkspace.tsx:19`

Generated handles also lack the reference's project/scene/version naming structure.

Evidence: `apps/api/src/techlit_api/studio_service.py:419`.

Required outcome:

- Build the complete New Element dialog with visual reference management.
- Expose existing backend metadata and folder capabilities.
- Add immutable state variants and multi-angle media management.
- Enforce the approved naming grammar without overwriting historical handles.

### 13. Several visible controls remain inert

Studio toolbar Filter, View, Upload, Share, and Publish have no handlers. Image Studio also has inert Filter/View and `@ Element` controls.

Evidence:

- `apps/web/components/layout/StudioShell.tsx:214`
- `apps/web/components/generators/ImageStudio.tsx:233`
- `apps/web/components/generators/ImageStudio.tsx:303`

Required outcome:

- Connect each visible action to a real workflow or remove it until available.
- Use the existing project asset upload, sharing, review, and publish APIs.
- Add functional filtering and grid/list view state.

### 14. Project Brief does not use approved project key art

The Project Brief always uses the placeholder project image rather than approved project media.

Evidence: `apps/web/components/studio/ProjectBriefWorkspace.tsx:82`.

Required outcome:

- Select an approved, versioned key-art Asset or Element image.
- Display an intentional empty state when no key art is approved.
- Link key art to its immutable asset version and review record.

## Reference conflict requiring a project override

`sampleHigsfirld.pdf` introduces project-specific rules that conflict with generic LIRA guidance. For example, the PDF bans "studio" while the LIRA character-sheet template uses "studio photographs". The PDF also recommends negative wording in places where LIRA requires positive generation language.

These rules should be resolved as Project Constitution overrides rather than hardcoded globally. The Constitution can store `banned_words`, but prompt compilation currently does not enforce them.

Required outcome:

- Define precedence: project Constitution, task-specific rules, then generic reference rules.
- Store project-specific sheet layout, period lock, banned words, and positive/negative language policy explicitly.
- Apply those overrides during compilation and audit.
- Add regression fixtures for conflicting rules.

## Recommended implementation order

1. Build one real pilot vertical slice using actual text, image, and video adapters and pinned workflows.
2. Add typed ShotCard, acting, voice, rights, Element-variant, and project-override contracts.
3. Compile from versioned knowledge packs and require a passing audit plus an approved PromptVersion for generation.
4. Connect AI Director, creative controls, real `@Element` selection, and generation manifests.
5. Complete Elements and visual Canvas workflows, including variants and authorization.
6. Run the pilot on actual models before expanding into large-scale sequence production.
7. Finish the remaining toolbar, filtering, view, and key-art UX after the production path is enforced.

## Suggested acceptance scenario

A complete vertical slice should demonstrate the following without bypassing policy:

1. Create a project and complete its required knowledge records.
2. Upload media with rights pending and confirm authorization explicitly.
3. Create and approve a character Element, acting master, fixed voice, and state variant.
4. Create a fully validated ShotCard using registered Elements.
5. Preview a task-scoped knowledge pack containing only the active records.
6. Compile image, video, and acting prompts from those immutable records.
7. Audit the prompts, patch one failed section, and approve the resulting revision.
8. Generate a real pilot using the approved PromptVersion and pinned workflow.
9. Review the result, record continuity, accept the shot, lock picture, and export a provenance manifest.
10. Confirm that every artifact links back to its source Assets, Elements, ShotCard, knowledge pack, prompt, rights records, model, workflow, and parameters.
