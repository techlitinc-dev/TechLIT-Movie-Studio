# Phase 03 — Story, knowledge packs, and AI Director

## Objective

Implement the story-aware production brain using OpenAI-compatible endpoints, scoped context, locked revisions, structured shot cards, three prompt lanes, and auditable AI Director changes.

## Dependencies

- Phases 00–02.
- A configured OpenAI-compatible `/chat/completions` endpoint.
- Project Constitution, Story/World/Cast records, and Element registry.
- Acting, image, and video rules from `ref/`.

## Deliverables

- Project Constitution, Story Bible, World/Look Bible, Cast Bible, and Locations/Props Bible editors.
- Locked per-act screenplay with scene index and change log.
- Stable-to-specific knowledge-pack builder.
- Story, breakdown, image, video, acting, and audit task agents.
- Shot-card editor and Prompt Workbench.
- AI Director and Chat with previewable structured diffs.
- Continuity tracker and downstream change-impact engine.

## 1. Build knowledge records and revisions

Implement typed documents for the ten-layer stack defined in the architecture:

1. Project Constitution.
2. Story Bible.
3. World and Look Bible.
4. Cast Bible.
5. Asset Registry index.
6. Locations and Props Bible.
7. Locked Script.
8. Breakdown and Shot Cards.
9. Prompt Records.
10. QA and Continuity Logs.

Each document has UUID, project, schema version, revision, content, status, author, source references, created-at, and content hash. Approval freezes the revision. Editing creates a draft successor.

The Project Brief UI uses the ten ordered headings in the main architecture. The Cast editor stores a 150–220 word master acting profile, fixed voice prompt, accent behavior, state list, manner summary, eye life, and rights flag.

## 2. Implement the screenplay and scene index

- Import Fountain, Final Draft export converted to an internal schema, or Markdown screenplay.
- Store acts, sequences, scenes, dialogue, action, characters, location, INT/EXT, and time.
- Lock per act, not by mutable filename alone.
- Assign zero-padded scene IDs (`S045`) and shot letters (`S045B`).
- Scene index includes location, cast, estimated minutes, sequence, status, and revision.
- Preserve exact dialogue text; prompt enhancement cannot alter it.

## 3. Implement the knowledge-pack builder

Create a pure `KnowledgePackBuilder` with task type, project, current act/scene/shot, selected Element versions, and token/byte budget as input.

Rules:

- Load records from stable to specific.
- Include the Constitution and short Story Bible where required.
- Expand Cast and Locations/Props only for active participants.
- Use the Asset Registry index for discovery and full descriptors/media only for selected assets.
- Include only the current script sequence for breakdown and the current scene/shot for prompting.
- Keep image, video, and acting rules in separate task packs.
- Record every source ID, revision, inclusion reason, content hash, and token estimate.
- Reject unresolved references or over-budget packs with actionable errors.

Expose `POST /v1/knowledge-packs:preview` so users can inspect exactly what will be sent before an LLM call. Redact secrets and media bytes from the preview.

## 4. Implement the OpenAI-compatible text adapter

Use the OpenAI SDK or a typed HTTP client with configurable base URL:

```text
POST {STORY_LLM_BASE_URL}/chat/completions
Authorization: Bearer <resolved-server-side-secret>
Content-Type: application/json
```

Adapter configuration contains model, timeout, maximum output tokens, temperature where supported, retry policy, and secret reference. Add a separate Responses adapter only after contract testing; compatibility with chat does not imply Responses support.

Each task has:

- Versioned system instructions.
- JSON Schema output.
- Knowledge-pack policy.
- Model profile and token budget.
- Deterministic pre/post validators.
- Provider request ID, token usage, cost, and latency logging.
- No automatic creative changes on retry.

Task identifiers:

```text
story_outline.v1
screenplay_scene.v2
shot_list.v1
shot_card.v2
character_profile.v1
image_prompt.v2
video_prompt.v3
acting_adaptation.v1
prompt_audit.v1
translation.v1
```

Validate content against both JSON Schema and business rules. Return field-level errors. A schema-repair call receives only the invalid response and schema, not unrelated project material.

## 5. Build story development and breakdown

### Story workspace

- Logline, one-page synopsis, act map, themes, tone, arcs, and ending.
- Generate outline candidates through `story_outline.v1`.
- Show candidate diff against the current revision.
- Require human story lock before full script generation.

### Breakdown agent

Input pack: Constitution, short Story Bible, one script sequence, Registry index, and Cast/Location lists.

Output:

- Acts, sequences, scenes, and ordered shot cards.
- Required characters, locations, props, voices, and states.
- Missing-asset requests.
- Initial continuity requirements.

Reject unknown Element handles. Missing assets become explicit production tasks rather than improvised model references.

## 6. Build the shot-card editor

Implement the five groups:

- **Material**: shot ID, scene, location, INT/EXT, time, era, characters/states, props, action, exact dialogue, duration, ratio, complexity, and first-frame requirement.
- **Direction**: objective, obstacle, stakes, task, beats, tactics, subtext, blocking, business, status, distance, gaze, listening, acting adaptation, and fixed voice.
- **Camera**: size, composition, field of view, height, distance, angle, side, movement, focus, light, and physics.
- **Edit**: cut, pace, handles, incoming state, next-shot hook, ambience, effects, and music intent.
- **Execution**: approved route, workflow, reference order/role, parameters, seed policy, candidate cap, budget, and approvals.

Show completion indicators and blocker messages before compilation.

## 7. Implement three prompt compilers

### Image compiler

- Compact natural prose with subject, layout, materials, light, palette, and photographic register.
- Structured dimensions, quality, and output format outside the prompt.
- Positive generation language and exact quoted visible text.
- Minimal CHANGE and exhaustive PRESERVE for edits.
- H3 Image or GPT Image adapter selected by task policy.

### Video compiler

Use current-shot sections: Scene Context, Active References, Location Map, First Frame/Blocking, Format, Optics, Camera, Action Timing, Physics, Lighting, Audio, and necessary local locks.

Validate first-frame occupancy, body/gaze direction, landmark distance, reference count, physical feasibility, lens consistency, exact dialogue, silence handles, and stale context.

### Acting compiler

Require objective, obstacle/stakes, two to four visible beats, tactics, listening, physical business, eye life, state continuity, and fixed voice when speaking. Keep wardrobe, camera, and color out of the acting paragraph.

## 8. Implement Prompt Workbench and audit

- Display raw direction, compiled prompt, reference manifest, parameters, and knowledge-pack revisions.
- Run deterministic validation before the LLM auditor.
- Auditor findings include code, section, severity, evidence, and proposed patch.
- Patch only failed sections and preserve approved dialogue/references/optics.
- Show side-by-side diff and require approval after material changes.
- Store prompt hash, compiler version, audit findings, approvals, and generation jobs.

## 9. Implement AI Director and Chat

AI Director can propose:

- Story and scene revisions.
- Shot lists and shot-card changes.
- Cast/location/prop requests.
- Acting adaptations.
- Camera, lighting, palette, and continuity changes.
- Prompt-section patches.

Chat answers project questions from a scoped pack and can invoke the same proposal tools. Neither interface directly publishes, spends, deletes, switches cloud mode, or edits locked records. Tool calls produce a preview with affected records, cost estimate, and Apply/Reject actions.

## 10. Implement continuity and change control

Continuity tracker stores one row per character per scene: wardrobe, wounds, dirt, wetness, hair/makeup, physical condition, and held props. State accumulates across the story and feeds subsequent asset selection.

A change to a locked brief, script, Bible, Element, or prompt creates a ChangeSet:

```text
ChangeSet → impacted scenes/cards/assets/knowledge packs/prompts/takes/timeline/deliveries
```

Mark dependents `stale`, preserve historical outputs, and require reapproval or regeneration. Support sequence batching of approximately 15–25 finished minutes and retain rejected versions with review reasons.

## Acceptance gate

- [ ] Every LLM call has an inspectable scoped knowledge pack and schema-valid output.
- [ ] A breakdown never invents unregistered Elements.
- [ ] Editing a locked act creates a ChangeSet and accurately marks dependent shots/prompts stale.
- [ ] Image, video, and acting compilers do not import each other's templates.
- [ ] Exact dialogue and active Element versions survive compilation and audit patches.
- [ ] AI Director cannot apply a change, spend budget, or start cloud compute without explicit approval.
- [ ] Provider timeout, malformed JSON, partial output, and rate-limit tests recover without duplicating accepted revisions.
- [ ] Prompt Workbench reproduces an identical prompt hash from identical source revisions.
