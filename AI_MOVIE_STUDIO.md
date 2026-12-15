# TechLIT AI Movie Studio

## Production architecture and implementation guide

### 1. Purpose

Build a production-grade AI film studio that takes a project from brief and screenplay through casting, locations, shot design, image generation, video generation, editorial, review, and final delivery.

The core platform uses:

- **MiniMax H3 Ref2VA** for reference-driven video with synchronized audio.
- **MiniMax H3 Image** for character sheets, locations, props, keyframes, and image edits.
- **ComfyUI** as the visual workflow editor and self-hosted execution engine for H3.
- **RunPod Pods** for on-demand GPU execution.
- **A RunPod network volume** for persistent model weights, approved workflows, and cloud job data.
- **OpenAI-compatible language-model endpoints** for story development, structured planning, prompt generation, and prompt auditing.
- **GPT Image** through the OpenAI Images API for complementary image generation, typography, reference composition, and controlled edits.
- **Higgsfield-style product patterns** for the two application shells, generators, project briefs, reusable Elements, visual Canvas, camera controls, Cast/Location Builders, and AI Director.

The central execution rule is:

> Local mode never creates or starts a RunPod Pod. A Pod can be created or started only after the user explicitly switches the project to cloud mode.

Local mode supports project development, story and prompt generation, asset management, editorial, and any explicitly enabled hosted API calls. Self-hosted ComfyUI/H3 jobs remain `waiting_for_cloud` until cloud mode is enabled.

#### Approved model boundary

The application exposes only these generative routes:

| Purpose | Approved route |
|---|---|
| Story, screenplay, structured planning, translation, and prompt work | Configured OpenAI-compatible language-model endpoint |
| Still generation and editing | MiniMax H3 Image through ComfyUI or the MiniMax Images API |
| Complementary still generation and editing | GPT Image through the OpenAI Images API |
| Reference-driven video, motion transfer, voice/dialogue, and native audio | MiniMax H3 Ref2VA through ComfyUI or an approved MiniMax endpoint |
| Exact first/last-frame video | MiniMax H3 FL2VA through ComfyUI |

The provider registry and server-side policy reject every other model identifier. Interface catalogs from the design references are interaction references only. Post-processing uses FFmpeg/FFprobe and explicit editorial operations; it does not introduce another generative model.

### 2. Reference interpretation and product decisions

The supplied references are implemented as follows:

| Reference | Platform feature derived from it |
|---|---|
| `ref/ACTING SKILL.md` | Character master profiles, scene-specific behavior, objectives, obstacles, tactics, beats, subtext, listening, eye life, physical business, status, and fixed voice identities |
| `ref/CINEDANCE HIGGSFIELD SKILL.md` | Current-shot isolation, first-frame occupancy, spatial blocking, reference control, field-of-view-based optics, motivated lighting, physics, timing, and prompt auditing |
| `ref/LIRA SKILL.md` | Separate image prompt compiler, compact natural prose, positive generation language, technical lighting, concrete materials, palette control, and minimal-change edit prompts |
| `ref/sampleHigsfirld.pdf` | Project records, character/prop/location Canvas, film setup, camera and lighting presets, versioned assets, shot cards, prompt workbench, and authorization gates |
| `ref/sampleHigsfirld2.pdf` | Elements browser, import/export, character/location/prop categories, drag-and-drop media, version and performer fields, status, folders, filters, and custom properties |
| `Principal Order.pdf` | Stable-to-specific knowledge loading, task-scoped knowledge packs, phase gates, early pilot validation, numbered project records, sequence batching, and long-film change/continuity control |
| `higgsfield.md` and `screenshots/` | Two application shells, generator composers, reference/frame pickers, Cast Builder, Element dialogs, `@mention` binding, inspectors, motion/audio workflows, global Assets, and usage/cost displays |

Three prompt lanes remain separate:

1. **Image prompts** describe the desired still image and its references.
2. **Video prompts** describe the current shot, space, optics, motion, lighting, physics, timing, and audio.
3. **Acting prompts** describe observable behavior under pressure. They contain no camera, color, or wardrobe instructions.

The acting master profile is the permanent source of truth. The system creates a scene-specific adaptation for each shot rather than pasting irrelevant physical actions into every scene. The character's separate voice prompt remains verbatim.

#### 2.1 Principal Order: stable-to-specific knowledge loading

A video model has no project memory. The context builder therefore supplies information from most stable to most specific:

1. **Project constants** — project rules, period, visual look, tools, and rights.
2. **Slow-changing assets** — characters, locations, props, voices, and their states.
3. **Scene-specific direction** — script excerpt, blocking, lighting, and continuity.
4. **Shot-specific execution** — the shot card, active references, prompt, and generation parameters.

No task receives the whole project. The context builder assembles a versioned knowledge pack containing the stable layers plus only the scene or shot slice required for that task. Image, video, and acting instructions remain isolated, and the final generation prompt remains a sealed current-shot document.

| Order | Knowledge record | Contents | Loaded when |
|---:|---|---|---|
| 1 | Project Constitution | Logline, runtime, format, tool routing, hard rules, period lock, banned words, naming, and rights status | Every task |
| 2 | Story Bible | One-page synopsis, act structure, themes, tone, character arcs, and what the ending changes | Every story-aware task, in short form |
| 3 | World and Look Bible | Setting, era, season, 60/30/10 palette, light logic, camera language, texture, and frame exclusions | Image and video tasks |
| 4 | Cast Bible | Manner paragraph, master acting profile, fixed voice prompt, accent conditions, state list, and rights flag per character | Only when the character participates in the task |
| 5 | Asset Registry | Approved tags, versions, descriptors, media, states, scene usage, and status | Always as an index; full media only when selected |
| 6 | Locations and Props Bible | Location plates by time/weather, geography maps, prop states, and associated assets | When present in the scene |
| 7 | Locked Script | Final scene text and exact dialogue, locked per act with change history | Breakdown and the current scene only |
| 8 | Breakdown and Shot Cards | Material, direction, camera, edit, and execution records | Prompt writing and generation |
| 9 | Prompt Records | Versioned image, video, and acting prompts | Generation and audit |
| 10 | QA and Continuity Logs | Approved takes, rejects, reasons, accumulated state, and review decisions | Review, editorial, and subsequent-shot planning |

The Constitution, Story Bible, World and Look Bible, Cast Bible, Asset Registry, and Locations/Props Bible must exist before production breakdown. The locked script is the seventh input; screenplay text alone does not define faces, places, lighting, or visual continuity.

#### 2.2 Task-specific knowledge packs

| Agent/task | Allowed knowledge pack | Structured output |
|---|---|---|
| Breakdown agent | Constitution, short Story Bible, one script sequence, Asset Registry index, Cast and Location lists | Shot cards, continuity requirements, and missing-asset requests |
| Image agent | Constitution, World and Look Bible, selected Registry records, LIRA-style image rules, and one asset request | Character sheet, location plate, prop, keyframe, or edit prompt |
| Video agent | Constitution, video portion of Look Bible, one shot card, Cast excerpts for characters in frame, CINEDANCE rules, and acting rules | One sealed prompt and ordered reference manifest per shot |

The story agent receives the Constitution, Story Bible, relevant character arcs, and only the act or sequence being written. The auditor receives the exact compiled prompt, its source shot card, active reference manifest, and applicable rules. The orchestrator records every knowledge-pack record ID and revision in the resulting job manifest so later edits cannot alter historical runs.

Each knowledge pack has a token/byte budget and an inclusion reason. Registry indexes contain summaries and pointers; full descriptors, media, and script text are expanded only for selected records. Deterministic filters enforce this scope before the LLM or model adapter is called.

### 3. Non-negotiable production rules

- The **Canvas is the asset source of truth**. A shot cannot reference an unregistered asset.
- Every AI task uses an explicit, versioned knowledge pack; loading the whole project into one context is forbidden.
- A pilot scene must pass on the actual pinned models before large-scale shot production begins.
- Every asset has an immutable ID, a version, a text descriptor, media references, a state, and rights metadata.
- Asset versions are never overwritten. Clean, wet, damaged, injured, or differently dressed states are separate versions.
- Every generated artifact is reproducible from a manifest containing the prompt, model, weights, workflow, code versions, parameters, references, and seed where supported.
- Image, video, and acting prompt templates are isolated from one another.
- Aspect ratio, dimensions, duration, quality, model, and seed are structured parameters, not prose embedded in an image prompt.
- Only current-shot references are sent to a video model. Stale tags and previous-scene prose are rejected.
- Human approval is required at story lock, character lock, keyframe lock, shot acceptance, picture lock, and final delivery.
- Real-person likeness, voice cloning, copyrighted material, and model licenses require recorded authorization before generation.
- Model weights are never downloaded during ordinary Pod startup. Startup verifies the approved files already present on the network volume.
- ComfyUI and model inference ports are private. Users access them through an authenticated gateway or secure tunnel.

### 4. System architecture

```text
┌──────────────────────────── LOCAL / ALWAYS-AVAILABLE CONTROL PLANE ───────────────────────────┐
│ Web Studio                                                                                   │
│ Project Brief · Elements · Canvas · Script · Shot Cards · AI Director · Timeline · Review   │
│                                                                                              │
│ Studio API                                                                                   │
│ Auth/RBAC · Projects · Assets · Rights · Prompt Compiler · Editorial · Cost/Budgets           │
│                                                                                              │
│ Orchestration                                                                                │
│ Job State Machine · Scheduler · Idempotency · Provider Adapters · RunPod Controller          │
│                                                                                              │
│ Data                                                                                         │
│ PostgreSQL · Redis/Queue · Audit Log · Artifact Object Storage · Local Preview Cache          │
└───────────────────────────────┬───────────────────────────────────────────────────────────────┘
                                │
              ┌─────────────────┼──────────────────────┐
              │                 │                      │
     OpenAI-compatible    OpenAI Images API      MiniMax hosted API
     story/prompt LLMs    GPT Image              H3 Image/video API
              │                 │                      │
              │                 └──────────────────────┤
              │                                        │
              ▼                                        ▼
┌──────────────────────────── ON-DEMAND RUNPOD DATA PLANE ────────────────────────────────────┐
│ Secure Cloud Pod, created only in cloud mode                                                 │
│ Authenticated Worker Gateway → Job Worker → ComfyUI API → H3 Image / H3 Ref2VA / FL2VA       │
│ FFmpeg/FFprobe · media validation · artifact uploader · metrics agent                         │
│                                                                                              │
│ Persistent network volume mounted at /workspace                                              │
│ /models · /workflow-releases · /inputs · /jobs · /cache                                       │
└──────────────────────────────────────────────────────────────────────────────────────────────┘
```

#### 4.1 Recommended implementation stack

| Layer | Recommended choice | Reason |
|---|---|---|
| Web application | TypeScript, Next.js, React | Rich Canvas, shot cards, timeline, and review interfaces |
| Studio API | Python, FastAPI, Pydantic | Typed media workflows and strong AI/Python ecosystem |
| Metadata | PostgreSQL | Projects, versions, rights, jobs, approvals, and audit records |
| Queue and leases | Redis plus durable worker implementation | Scheduling, distributed locks, heartbeats, and backpressure |
| Artifact storage | S3-compatible object storage with versioning | Durable deliverables, signed downloads, lifecycle rules, and backup |
| Cloud execution | Pinned container image on RunPod Secure Cloud | Repeatable ComfyUI and media runtime |
| Media | FFmpeg, FFprobe, OpenTimelineIO | Validation, proxies, conform, loudness, and editorial interchange |
| Observability | OpenTelemetry, Prometheus-compatible metrics, structured logs | Cross-provider tracing and operational diagnosis |

Use managed PostgreSQL, Redis, object storage, secrets, and observability in production. Local development can use containers for those services. Run a single pinned application container in each RunPod Pod; do not depend on Docker Compose inside the Pod.

### 5. Execution modes and RunPod lifecycle

#### 5.1 Mode contract

| Capability | Local mode | Cloud mode |
|---|---:|---:|
| Brief, script, storyboard, shot cards | Yes | Yes |
| OpenAI-compatible story and prompt calls | Yes, if enabled | Yes |
| GPT Image or hosted MiniMax APIs | Yes, if enabled | Yes |
| Asset registry, review, editorial, export | Yes | Yes |
| Self-hosted ComfyUI/H3 generation | Queued as `waiting_for_cloud` | Yes |
| Create/start RunPod Pod | Forbidden | Allowed |
| Stop/terminate Pod after draining | Yes | Yes |

A generate button must not implicitly change execution mode. In local mode it creates a persisted job request and displays `waiting_for_cloud`.

#### 5.2 Cloud state machine

```text
LOCAL
  │ user selects Cloud
  ▼
CLOUD_REQUESTED → PREFLIGHT → PROVISIONING → STARTING → READY → BUSY
                     │             │           │          │
                     └─────────────┴───────────┴──────────┴→ FAILED
                                                            │
READY/BUSY ── user selects Local ──→ DRAINING → SYNCING → TERMINATING → LOCAL
```

The RunPod controller enforces all of these conditions before `create` or `start`:

1. Project `desired_mode` is `cloud`.
2. The requesting user has `cloud:execute` permission.
3. Budget, rights, license, and workflow preflight checks pass.
4. The selected GPU is available in the network volume's data center.
5. A cloud-session record and idempotency key exist.
6. No duplicate active Pod is assigned to the same cloud session.

Switching to local mode first stops new job dispatch. The default behavior is to drain running jobs, upload and checksum outputs, write the final job state, then terminate the Pod. A user with operations permission may choose cancellation instead. Termination removes the compute resource; the attached network volume and its data remain.

#### 5.3 Cost controls

- Set an idle timeout, maximum cloud-session duration, per-project budget, and per-job attempt cap.
- Show GPU cost, hosted API cost, storage cost, and accepted-shot cost separately.
- Stop or terminate only after the output uploader confirms all committed artifacts.
- Configure low-balance alerts. Network-volume storage charges continue while no Pod is running.
- A stopped Pod can still incur storage charges and may fail to restart if its original host has no free GPU. Prefer a fresh Pod from the pinned template when deterministic recovery is more important than preserving container-local state.

### 6. Storage design

#### 6.1 Responsibilities

| Store | Contents | Lifecycle |
|---|---|---|
| RunPod network volume | Model weights, approved workflow releases, cloud input mirror, active job scratch | Persistent across Pod termination |
| Artifact object storage | Approved source assets, generated masters, proxies, audio, timeline exports, manifests | Versioned, backed up, retention-controlled |
| PostgreSQL | Structured project, rights, prompt, workflow, job, and review metadata | Backed up with point-in-time recovery |
| Local preview cache | Small proxies and currently edited media | Disposable |
| Pod container disk | Application code and temporary runtime files | Disposable |

The network volume is not the sole backup for final media. RunPod's S3-compatible interface does not provide bucket versioning or object lock, so copy valuable artifacts to independent versioned object storage.

#### 6.2 Network-volume layout

```text
/workspace/
  models/
    diffusion_models/
      minimax_h3_ref2va_pruned_int8_convrot.safetensors
      minimax_h3_fl2va_pruned_int8_convrot.safetensors       # optional keyframe lane
      minimax_h3_image_pruned_int8_convrot.safetensors
    text_encoders/
      qwen3vl_32b_minimax_h3_nvfp4_awq.safetensors
      qwen3vl_32b_minimax_h3_int8_convrot.safetensors        # only if selected workflow requires it
      qwen3.5_9b_w4a8_gptq.safetensors                       # optional H3 Image prompt expander
    vae/
      minimax_h3_video_vae_fp16.safetensors
      minimax_h3_audio_vae_fp32.safetensors
      minimax_h3_image_vae_fp16.safetensors
    loras/
      <approved-and-versioned-loras-only>
  model-manifests/
    <release-id>.json                                        # SHA-256, source, revision, license
  workflow-releases/
    <workflow-release-id>/
      workflow.api.json
      workflow.ui.json
      bindings.json
      manifest.json
  inputs/
    <project-id>/<job-id>/...
  jobs/
    <project-id>/<job-id>/
      request.json
      output/
      logs/
      checkpoints/
  cache/
    huggingface/
    torch/
```

Store only the files required by the selected workflow release. H3 Image and H3 video can share a text encoder only when both pinned workflows name the identical artifact and revision.

#### 6.3 ComfyUI model paths

Set `ComfyUI/extra_model_paths.yaml` in the image or render it at startup from a validated template:

```yaml
techlit_models:
  base_path: /workspace/models/
  diffusion_models: diffusion_models/
  text_encoders: text_encoders/
  loras: loras/
  vae: vae/
```

Restart ComfyUI after changing this file. The readiness check must enumerate the required models and compare their SHA-256 hashes with the approved model manifest before accepting jobs.

#### 6.4 Uploading without a Pod

Use RunPod's S3-compatible API to pre-populate the volume without starting compute:

```bash
aws s3 cp ./model.safetensors \
  s3://NETWORK_VOLUME_ID/models/diffusion_models/model.safetensors \
  --region DATACENTER_ID \
  --endpoint-url https://s3api-DATACENTER_ID.runpod.io/ \
  --cli-read-timeout 7200
```

Use the separate RunPod S3 access key and secret, not the RunPod control-plane API key. Files larger than 500 MB require multipart upload; the AWS CLI handles this automatically. For many files, upload in small batches rather than relying on one large `aws s3 sync` operation. Record a checksum for every uploaded file.

Create the network volume in the same data center where the required GPU type is available. Volume capacity can be increased but not decreased. Data does not automatically replicate between volumes or regions.

### 7. Model and provider routing

#### 7.1 Routing table

| Task | Default route | Alternate route |
|---|---|---|
| Story research, outline, screenplay, scene breakdown | Configured OpenAI-compatible LLM | Another approved LLM profile |
| Character/location/prop prompt drafting | OpenAI-compatible LLM with image-prompt policy | Manual prompt editor |
| Character sheets, location plates, props, keyframes | H3 Image in ComfyUI | Hosted MiniMax H3 Image |
| Multi-reference image composition or edit | H3 Image in ComfyUI | H3 Image API or GPT Image |
| Typography-heavy art or product-style prop | GPT Image or H3 Image after benchmark | Human motion-graphics/compositing pass |
| Reference-driven acting/video with native audio | H3 Ref2VA in ComfyUI | Hosted Ref2VA provider |
| Exact first/last-frame animation | H3 FL2VA in ComfyUI | Hosted keyframe video provider |
| Prompt audit | Deterministic validator plus LLM auditor | Human director review |
| Video assembly, proxy, loudness, validation | FFmpeg/FFprobe worker | Editorial workstation |

#### 7.2 MiniMax H3 Ref2VA

Ref2VA means **reference to audio-video**. It is the primary shot generator when identity, location, props, motion, camera references, or voice must carry into a newly composed shot.

Production constraints for the open H3-Base ComfyUI path:

- Use the dedicated **Ref2VA** diffusion model; FL2VA weights are not interchangeable.
- Accept reference images, video, and audio. The documented H3-Base limits are up to 9 images, 3 video clips, and 3 audio clips; enforce the selected workflow's stricter limits if any.
- Provide at least one reference and assign every reference a role: identity, wardrobe, location, prop, style, motion, camera, or voice.
- Address references in connection order with tags such as `<Picture 1>`, `<Video 1>`, and `<Audio 1>`.
- Native H3-Base output uses a 768-pixel short edge, 24 FPS, and synchronized stereo audio. The supported duration grid is `17k + 5` frames, with 4–15 second outputs.
- For 16:9, use the native `1344 × 768` canvas and dimensions aligned to multiples of 32.
- The open H3-Base release does not include MiniMax's Context-IR or Regenerate-2K components. Label any 2K/4K delivery produced by later upscaling as post-processed.
- Use the optional Ref2VA four-step Turbo LoRA only as a separately approved workflow. Record the LoRA, strength, step count, and quality comparison; do not silently substitute it for the final-quality baseline.

Use FL2VA instead when one supplied frame must be the exact opening composition or when start and end keyframes define the shot.

#### 7.3 MiniMax H3 Image

Use one pinned ComfyUI release that supports both H3 video and H3 Image. ComfyUI `0.45.0` is the documented minimum baseline for H3 Image and also satisfies the H3 video requirement of `0.30.0` or later; qualify and pin the exact patch release used in production.

For the ComfyUI H3 Image INT8 baseline:

- One checkpoint supports text-to-image and multi-reference editing.
- The native template targets approximately 16-megapixel output without a separate upscaler.
- The distilled baseline uses 6 steps and CFG 1, with no negative prompt.
- Use detailed English prompts and positive descriptions of the desired result.
- The optional prompt expander is a distinct model and must appear in the workflow manifest.
- Benchmark memory and latency on the chosen RunPod GPU. An 80 GB GPU is a known reference configuration for the roughly 55 GB INT8 file set, not a universal minimum.

The hosted MiniMax H3 Image adapter uses:

- `POST {MINIMAX_BASE_URL}/v1/images/generations`
- `POST {MINIMAX_BASE_URL}/v1/images/edits`
- `model: MiniMax-H3-Image` or the approved high-speed variant

The hosted API supports 1–16 reference images, structured output sizing, URL or base64 results, and optional streaming. Download URL results immediately and checksum them into artifact storage. Inspect every item in `data[]`: MiniMax can return HTTP 200 with partial per-image failures. Persist `revised_prompt` whenever prompt enhancement is enabled.

#### 7.4 GPT Image

Use the official OpenAI SDK with configurable model, size, quality, and output format:

- `POST /v1/images/generations` for generation.
- `POST /v1/images/edits` for reference-based edits and masks where supported.
- The Responses API image tool is optional for conversational multi-turn editing.

The brief names GPT Image 2; keep `gpt-image-2` as a configuration value rather than hard-coding it. Select the currently approved GPT Image model in provider settings and record it in every artifact manifest. Do not assume a third-party OpenAI-compatible text endpoint also supports OpenAI's Images API.

For surgical edits, send the original image, one narrow change, and an exhaustive preservation list. Treat masks and markup as guidance, inspect global drift, and retain the original as an immutable parent asset.

#### 7.5 OpenAI-compatible story and prompt endpoints

Create named provider profiles with:

```yaml
provider_profiles:
  story_primary:
    protocol: openai_chat_completions
    base_url: https://provider.example/v1
    api_key_secret: secret://studio/story-primary
    model: approved-story-model
    timeout_seconds: 120
    max_output_tokens: 8192
  prompt_auditor:
    protocol: openai_chat_completions
    base_url: https://provider.example/v1
    api_key_secret: secret://studio/prompt-auditor
    model: approved-auditor-model
    timeout_seconds: 90
```

Support `/chat/completions` as the compatibility baseline. Add `/responses` only through a separate capability-tested adapter. Never send provider secrets to the browser, ComfyUI workflow JSON, prompts, or job logs.

Each language-model task has a versioned system prompt, JSON Schema, model profile, token budget, and validation policy:

- `story_outline.v1`
- `screenplay_scene.v2`
- `shot_list.v1`
- `shot_card.v2`
- `character_profile.v1`
- `image_prompt.v2`
- `video_prompt.v3`
- `acting_adaptation.v1`
- `prompt_audit.v1`

The LLM proposes structured content; deterministic code validates it and creates the actual provider request. A malformed response is repaired against the schema or rejected. A retry must not silently rewrite an approved story fact, asset ID, dialogue line, or shot constraint.

### 8. ComfyUI execution layer

#### 8.1 Workflow registry

A workflow release contains:

- UI workflow JSON for artists.
- API-format workflow JSON for execution.
- ComfyUI version and custom-node lockfile.
- Model manifest and expected SHA-256 hashes.
- A binding map from semantic inputs to stable node IDs and input fields.
- Supported resolutions, durations, reference counts, and sampler settings.
- A test suite and golden output set.
- Approval state: `draft`, `qualified`, `production`, `retired`.

Example binding map:

```json
{
  "workflow_release": "h3-ref2va-film-v1",
  "bindings": {
    "prompt": {"node": "42", "field": "text"},
    "negative_prompt": null,
    "seed": {"node": "51", "field": "seed"},
    "reference_images": {"node": "60", "field": "images"},
    "width": {"node": "31", "field": "width"},
    "height": {"node": "31", "field": "height"}
  }
}
```

Only allowlisted bindings can be patched. Reject unknown node IDs, arbitrary file paths, unexpected custom nodes, or a workflow whose hash differs from the approved release.

#### 8.2 Job execution sequence

1. Orchestrator validates rights, assets, prompt, budget, and workflow release.
2. Worker creates `/workspace/inputs/<project>/<job>/` and `/workspace/jobs/<project>/<job>/`.
3. Input fetcher downloads approved media through an allowlisted object-storage client and verifies hashes.
4. Worker patches a copy of the API workflow with prompt, parameters, seed, and ordered references.
5. Worker submits the graph to ComfyUI `POST /prompt` and stores the returned `prompt_id`.
6. Worker consumes `/ws` progress and heartbeats the job lease. It reconciles through `/history/{prompt_id}` after disconnects.
7. Worker collects declared outputs, probes them with FFprobe, computes hashes, and writes a result manifest.
8. Uploader writes to a temporary object-storage key, verifies size and checksum, then commits the artifact record and moves the job to `succeeded`.
9. The scheduler releases capacity. Temporary inputs and rejected outputs follow the retention policy.

ComfyUI's image upload endpoint can be used for images. Stage video and audio through the controlled per-job input directory and the pinned workflow's supported loaders. The worker must expose logical asset IDs, never arbitrary host filesystem paths.

#### 8.3 Capacity and isolation

- Start with one active H3 graph per Pod and increase concurrency only after memory and quality tests.
- Give each job a unique input/output directory and a single writer.
- When multiple Pods share the volume, mount model directories read-only where practical and never write to a shared job directory.
- Pin custom nodes and Python dependencies in the container. Disable runtime installation from arbitrary repositories.
- Keep ComfyUI on loopback or a private interface behind the authenticated worker gateway.
- Provide cancellation through job state plus ComfyUI `/interrupt`; cleanup still runs in a `finally` path.

### 9. Higgsfield-style studio experience

#### 9.1 Navigation

- **Project Brief**: logline, synopsis, genre, era, themes, audience, runtime, aspect ratio, visual register, palette, lighting bible, audio bible, and approvals.
- **Elements**: searchable registry with All, Characters, Locations, and Props tabs; folders; active/draft filters; import/export CSV; drag-and-drop media; and New Element.
- **Canvas**: visual grouping for Main, Antagonist, Supporting, Minor, and Crowd characters; prop columns; and locations by act and scene.
- **Script**: scene editor, dialogue, story objectives, rights notes, and locked revisions.
- **Storyboard**: ordered shot cards, generated keyframes, reference tray, and continuity view.
- **AI Director**: constrained chat that edits structured drafts and shows diffs before applying them.
- **Prompt Workbench**: compiled prompts, audit results, immutable versions, and section-level patches.
- **Timeline**: video/audio tracks, trims, transitions, markers, captions, versions, and export.
- **Jobs**: queue, GPU/session status, provider status, cost, retries, logs, cancellation, and orphan recovery.
- **Review**: side-by-side versions, frame comments, acceptance checklist, and approval history.
- **Settings**: providers, model releases, cloud policy, budgets, storage, security, and license records.

#### 9.2 Element editor

Every Element supports:

- Name, immutable ID, version, category, description, performer, status, and custom properties.
- Text descriptor and structured attributes.
- One or more images, video references, and audio references.
- Parent version and edit history.
- State variant such as clean, wet, injured, night, dawn, or damaged.
- Rights holder, consent/authorization record, permitted uses, territory, and expiry.
- Preview, checksum, dimensions, duration, color space, and source model manifest.

Naming examples:

```text
@char_CB_Kel_v9
@loc_CB_warehouse_s6_v2
@prop_CB_fieldRecorder_s26_v2
```

Car interiors and other rig-specific insert geographies can be classified as props with an associated interior plate. Location variants record act/scene, time, weather, and period.

#### 9.3 Film setup and presets

Project presets include:

- Genre: comedy, action, general, epic, drama, noir, horror, or custom.
- Era: explicit year or period with a period-lock rule.
- Tempo: chaotic, dynamic, calm, single-shot, or custom.
- Capture register: modern digital, 35 mm, 8 mm, DV camcorder, or custom.
- Lens character: clean, anamorphic, vintage anamorphic, warm vintage, halation, or custom.
- Aperture intent: shallow, moderate, or deep focus.
- Camera movement library: fixed, pan, tilt, dolly, tracking, crane, orbit, handheld, and custom operator behavior.
- Palette: named colors and 60/30/10 proportions derived from the brief or references.
- Lighting: source, direction, camera side, exposure priority, contrast, atmosphere, and continuity notes.

Presets populate structured fields. The compiler translates them into model-specific language. Camera metadata alone is not treated as a reliable video-generation control.

#### 9.4 Project Brief template

The Project Brief editor uses these headings in order:

1. **Logline and one-paragraph story**.
2. **Numbers** — target runtime, scene count, asset count, shot count, and premiere/delivery date.
3. **Tools** — the approved model and provider for images, edits, video, voice, music, sensitive-content routing where legally permitted, and finishing.
4. **Setting and period rule** — location, year/era, season, technology rules, and frame exclusions.
5. **Cast** — performers, rights status, and a one-line manner summary for each principal character.
6. **Skills and rules** — the image, video, and acting playbooks and the scope of each.
7. **Lessons carried over** — scene context, first-frame lock, dialogue silence tails, beat-by-beat acting, and project-specific model lessons.
8. **The main consistency problem** — the project's identity/continuity risks and the controls used to contain them.
9. **Breakdown method** — sequence structure and the shot-card format.
10. **Asset rules** — naming, immutable versions, state variants, Canvas approval, and rejected-version archive.

The brief is versioned. Changing a locked brief field triggers impact analysis across affected scenes, assets, shot cards, prompts, jobs, and deliveries.

### 10. Story-to-shot data model

#### 10.1 Core records

```text
Project
  ├── Constitution / StoryBible / WorldLookBible / CastBible
  ├── StoryRevision → Act → Sequence → Scene → Shot
  ├── Element → ElementVersion → ReferenceAsset
  ├── CharacterProfile → SceneActingAdaptation
  ├── ShotCard → PromptVersion → PromptAudit
  ├── KnowledgePack → source record IDs + revisions + inclusion reasons
  ├── WorkflowRelease → GenerationJob → Artifact → ReviewDecision
  ├── ContinuityRecord / ChangeSet / ImpactReport
  ├── TimelineRevision → Delivery
  └── RightsRecord / Budget / CloudSession / AuditEvent
```

Every record has `id`, `project_id`, `created_by`, `created_at`, `updated_at`, and `revision`. Prompt versions, assets, workflows, and delivery manifests are immutable after approval.

#### 10.2 Shot card

The shot card has four creative groups and one execution group.

**Material**

- Shot ID such as `S045B`, scene, story beat, location and Element version.
- INT/EXT, time of day, era, weather, and continuity state.
- Active characters and exact state versions.
- Active props, vehicles, animals, and reference media.
- One to three sentence action summary.
- Verbatim dialogue and speaker.
- Duration, aspect ratio, complexity, and required first frame.

**Direction**

- Scene objective, obstacle, stakes, and what changes.
- Character task as a verb aimed at another person.
- Beat map and tactics.
- Blocking, physical business, status, distance, gaze, and listening.
- Scene-adapted acting and fixed voice identity.

**Camera**

- Shot size, composition, field of view, height, distance, angle, and camera side.
- Camera movement and focus behavior.
- Lighting source/direction and exposure priority.
- Physics and material behavior.

**Edit**

- Cut type, pace, handles, incoming continuity, and hook into the next shot.
- Dialogue pauses, ambience, sound effects, and music intent.

**Execution**

- Provider, model, workflow release, route reason, parameters, and seed policy.
- Reference order and role for each input.
- Prompt and audit versions.
- Budget limit, maximum attempts, approval state, and output requirements.

The UI flags missing objectives, references, rights, or technical parameters before a generation can be submitted.

#### 10.3 Project exchange filesystem

PostgreSQL and object storage remain authoritative. The studio also imports/exports a numbered, human-readable project tree for collaboration and archive:

```text
PROJECT_CODE_Title/
  00_CONSTITUTION/
    project_brief.md
    hard_rules.md
    rights_register.xlsx
    tools_and_models.md
  01_STORY/
    synopsis_1page.md
    act_structure.md
    character_arcs.md
  02_SCRIPT/
    script_v01_LOCKED.md
    scene_index.xlsx
    change_log.md
  03_BIBLES/
    world_and_look.md
    cast_bible/
    locations_props_bible.md
    acting_profiles/
    voices/
  04_REFERENCES/
    look/
    camera/
    motion/
    voice/
    reference_index.md
  05_SKILLS/
    image_skill.md
    video_skill.md
    acting_skill.md
  06_ASSETS/
    characters/
    locations/
    props/
    vehicles/
    voices/
    registry.xlsx
    rejected/
  07_BREAKDOWN/
    ACT_1/
    ACT_2/
    ACT_3/
    continuity_tracker.xlsx
  08_PRODUCTION/
    ACT_1/
      S045/
        S045B/
          card.md
          prompt_v01.md
          refs_manifest.json
          takes/
          approved/
  09_EDIT/
    assemblies/
    audio/
    music/
    vfx_fixes/
  10_DELIVERY/
    masters/
    trailers/
    archive/
```

Scene numbers are zero-padded (`S045`) and shots carry a letter (`S045B`). The same shot ID appears on its card, prompts, jobs, takes, review records, and exports. File exports carry an immutable version suffix and manifest hash. Spreadsheet exports include stable record IDs so re-import does not create duplicates.

### 11. Prompt compiler

#### 11.1 Shared compiler behavior

The compiler receives a locked shot card and approved Element versions. It produces a sealed current-shot document. It must:

- Include only active characters, props, locations, and references.
- Preserve dialogue exactly.
- Resolve references to immutable versions and explicit connection order.
- Separate creative content from API parameters.
- Reject unresolved placeholders, duplicate IDs, stale tags, and contradictory constraints.
- Produce a deterministic prompt hash from normalized content.
- Record the compiler version and source record revisions.

#### 11.2 Image lane

Follow the LIRA-inspired rules while using H3 Image and GPT Image as the primary providers:

- Use compact natural prose, normally 80–150 words, rather than keyword stacking.
- Describe subject count, layout, camera anchor, materials, light, palette, and photographic register.
- Use positive generation language. State an empty location as `empty deserted interior`; state an unbranded surface as `plain unbranded matte surface`.
- Put aspect ratio, dimensions, quality, and output format in request fields.
- Use exact quoted copy and font/weight/color for visible text.
- Do not use real-person names as identity shortcuts. Use approved descriptive anchors and authorized references.
- Use `film character sheet` and `studio photographs` for photoreal sheets when the selected model responds well to those terms; qualify banned or triggering words per model benchmark rather than applying image rules to video.
- Apply rule-of-thirds composition where useful, except rigid contact sheets and technical prop layouts.

For edits:

```text
Edit the image: [one-line goal].

CHANGE: [one precise change; pair any removal with the resulting background or fill].

PRESERVE EXACTLY:
- Identity, face, body, wardrobe, props, and their positions
- Location geometry, camera angle, framing, and cropping
- Light direction, shadows, reflections, palette, contrast, grain, and falloff
- Every other element not named in CHANGE

ONLY CHANGE: [restate the single change]. 100% identical otherwise.
```

Start with the smallest practical change. H3 Image and GPT Image outputs are compared against the parent; if either drifts, narrow the change and strengthen preservation rather than rebuilding the whole frame through an edit.

#### 11.3 Video lane

The CINEDANCE-style compiler performs deconstruction, failure diagnosis, development, and delivery. Recommended prompt sections are:

```text
SCENE CONTEXT
ACTIVE REFERENCES
LOCATION MAP
FIRST FRAME AND SPATIAL BLOCKING
FORMAT MODE
OPTICS
CAMERA
ACTION TIMING
PHYSICS
LIGHTING
AUDIO
POSITIVE CONSTRAINTS
```

Required behavior:

- Describe only the current shot, without scene-number debris or previous-scene wording.
- State the first visible frame and require all essential subjects to be present immediately.
- Specify screen position, world position, landmark distance, body direction, gaze target, and movement path.
- Default to one continuous take. If multiple shots are necessary, define every shot and explicit cut; preserve geography, screen direction, wardrobe, props, damage, atmosphere, and emotional progression.
- Choose field of view by content: normal for grounded action, wide for environmental geography, telephoto for portrait/observation, and a separate insert for detail.
- Describe observable optical outcomes and physical camera distance instead of relying only on millimeters or lens brands.
- Describe camera movement as operator behavior and avoid contradictory compound moves.
- Specify gravity, mass, inertia, contact, friction, cloth/hair delay, and fluid/particle behavior where relevant.
- Lock the light source, direction, camera side, and exposure priority.
- Use feasible timing blocks and describe characters already in action states rather than long chains of transitions.
- Only quoted dialogue is spoken. Non-speakers listen silently. No subtitles, captions, ad-libs, or unrequested off-screen voices.
- Add approximately one second of clean silence after spoken lines where editorial handles are needed.
- Use short local failure-prevention locks instead of a large generic negative block.

#### 11.4 Acting lane

Each recurring character has a 150–220 word master profile covering:

- Age, build, posture, and physique as biography.
- Psychological engine expressed through observable behavior.
- Vocal profile.
- Triggered tics, concealment behavior, facial mask, and the condition that cracks it.
- Named gait with weight and rhythm.
- Eye life, including gaze targets, micro-saccades, blink quality, catchlights, and eyes leading thought.
- A conditional transformation and, where appropriate, one softening target.

Each shot adaptation includes only characters in frame and contains:

- Objective as a verb aimed at a partner.
- External or internal obstacle and meaningful stakes.
- Two to four visible beat changes with changing tactics.
- Subtext that leaks through behavior rather than emotion labels.
- Reactions beginning before a partner finishes speaking and assessment before response.
- Physical business, interrupted-action accents, motivated distance changes, and status behavior.
- Continuous physical/emotional state across cuts.
- The exact fixed voice prompt only when that character speaks.

Hero-shot acting should score at least 4 on the supplied 0–5 performance scale before release.

#### 11.5 Auditor and workbench

Run deterministic validation first, then an LLM auditor with the same explicit checklist. The auditor returns machine-readable findings:

```json
{
  "status": "fail",
  "findings": [
    {
      "code": "FIRST_FRAME_UNOCCUPIED",
      "section": "FIRST FRAME AND SPATIAL BLOCKING",
      "severity": "blocker",
      "evidence": "The opening contains only the warehouse exterior.",
      "patch": "Open with KEL already beside the rear door, hand on the handle."
    }
  ]
}
```

A repair patches only the failed sections and creates a new prompt version. It must preserve approved dialogue, active references, optics, and all unaffected sections. The workbench displays the diff and requires approval after material changes.

### 12. Production workflow

Production advances through explicit gates. A later phase can prepare drafts, but cannot mark its output approved until the preceding gate passes.

| Phase | Work | Gate before moving on |
|---:|---|---|
| 0. Foundation | Constitution, rights register, provider/tool decisions, budget, and security policy | Rights confirmed for every real-person asset; H3 licenses and provider use approved |
| 1. Story | One-page synopsis, act map, tone, themes, ending, and character arcs | One-page story and act structure locked |
| 2. Script | Full screenplay, scene numbering, exact dialogue, and scene index | Script locked per act; subsequent edits require a change set and impact report |
| 3. Bibles | World/Look, Cast, Locations/Props, acting profiles, voices, and state lists | Every principal character has a manner profile, fixed voice, eye life, rights flag, and state list |
| 4. References | Look images, camera/motion clips, voice clips, and source media | Every reference is approved, checksummed, and labeled by what it controls: look, identity, geography, camera, motion, prop, or voice |
| 5. Asset production | Character sheets, plates, props, voices, keyframes, and narrow edits | Registry updated; every asset approved, named, versioned, and available on Canvas |
| 6. Breakdown | Shot cards, acting adaptations, reference manifests, and continuity requirements for every scene | No card has a missing goal, task, asset, right, dialogue line, or technical constraint |
| 7. Pilot scene | Generate one representative full scene end to end on the actual pinned models, including edit and QC | Image/video/acting rules, reference budgets, latency, quality, and cost assumptions validated; workflow lessons recorded |
| 8. Production | Compile and audit prompts, generate keyframes and Ref2VA/FL2VA candidates, and batch by sequence rather than script order | Each shot's assets and prompt are approved before generation; candidate count and spend remain within budget |
| 9. QA and continuity | Probe outputs, approve/reject takes, patch prompts, and update accumulated character/prop/location state | Continuity sheet is clean for the entire sequence and all accepted takes have provenance |
| 10. Edit and sound | Assembly, dialogue seams, approved music/effects, mix, captions, color, and finishing | Picture and sound cut locked; timeline and source revisions reconcile |
| 11. Delivery | Masters, versions, trailers, archive, and provenance package | Final technical QC, rights review, checksums, and delivery approval pass |
| 12. Cloud teardown | Stop dispatch, drain/cancel jobs, confirm artifact commits, and terminate compute | No active job or uncommitted output remains; network volume and audit records persist |

The pilot is deliberately early. Prompt lessons and failure triggers are model- and workflow-specific; validating them on one scene prevents a large production batch from inheriting a false assumption.

Cloud execution occurs inside Phases 5, 7, 8, and 11 only after the user switches to cloud. The controller provisions one authorized session, verifies model/workflow hashes, and dispatches queued ComfyUI jobs. Local mode continues to support story, planning, hosted API calls where enabled, review, and editorial.

#### 12.1 Long-form and change controls

For feature-length projects, enable these controls regardless of runtime; they become mandatory for productions targeting roughly 180 minutes:

- **Continuity tracker** — one row per character per scene for wardrobe, wounds, dirt, wetness, hair/makeup, physical condition, and props held. Wear and injury accumulate across the story and feed asset-state selection on every card.
- **Reference-budget validator** — check each shot against the selected workflow's limits before prompt generation. For the documented H3 Ref2VA baseline, reject more than 9 images, 3 videos, or 3 audio clips and require the director to select the highest-value references.
- **Change control** — a locked-script or Bible edit creates a change set listing every affected scene, shot card, asset, knowledge pack, prompt, generated take, timeline segment, and delivery. Dependents become `stale` until reviewed and regenerated or explicitly reapproved.
- **Sequence batching** — group the film into sequences of approximately 15–25 finished minutes. Complete the sequence's assets, pilot-relevant tests, and breakdown before generating its shots.
- **Single status field** — every card and asset exposes one primary status: `draft`, `approved`, `in_production`, or `locked`. Rights, review, and generation states remain separate dimensions rather than overloading this creative status.
- **Rejected-version archive** — retain rejected prompts, takes, review reasons, and manifests under retention policy. They provide regression examples and prevent repeated failures.
- **Impact-aware navigation** — from any changed record, show downstream dependencies and provide a bulk `mark stale` action with an audit event.

### 13. Quality gates

#### 13.1 Automated media QC

Every output receives:

- File existence, nonzero size, checksum, and safe media-type validation.
- FFprobe container, codec, dimensions, FPS, duration, frame count, color, audio sample rate, and channel checks.
- Decode test through the full file.
- Black/frozen-frame, silence, clipping, and extreme loudness checks.
- Optional OCR, face similarity, flicker, and temporal-consistency signals as review aids.
- Proxy generation and waveform/thumbnail extraction.

Automated similarity or aesthetic scores cannot approve a shot by themselves.

#### 13.2 Creative acceptance

- Correct subjects and approved Element versions in frame one.
- Stable identity, wardrobe, props, handedness, wounds, and weather state.
- Correct screen direction, geography, gaze, and camera side.
- Intentional optics without lens drift.
- Physical motion with weight and contact.
- Motivated light and consistent palette.
- Acting score of 4+ for hero shots, with live eyes, listening, tactics, and beat changes.
- Exact dialogue, intelligible voice, clean editorial handles, and no unrequested speech.
- Continuity with adjacent shots and a useful edit hook.

#### 13.3 Model-release qualification

Before promoting a model, ComfyUI version, custom node, LoRA, quantisation, or workflow:

- Run a fixed benchmark set for faces, hands, ensembles, text, materials, camera motion, physics, dialogue, ambience, and long duration.
- Use the same prompts, references, seeds, steps, and output shape for comparisons.
- Measure cold start, warm latency, peak VRAM, failure rate, cost, and accepted-output rate.
- Store golden outputs and human scores with the release.
- Require an explicit rollback release.

### 14. Studio API contract

Use REST for commands and WebSocket or server-sent events for progress. Mutating endpoints accept an idempotency key.

| Endpoint | Purpose |
|---|---|
| `POST /v1/projects` | Create project and brief |
| `POST /v1/projects/{id}/story:generate` | Create a structured story-generation job |
| `POST /v1/knowledge-packs:preview` | Resolve and display the exact scoped records supplied to an AI task |
| `POST /v1/projects/{id}/change-sets` | Propose a locked-record edit and compute downstream impact |
| `POST /v1/change-sets/{id}:apply` | Apply an approved change and mark dependents stale |
| `POST /v1/scenes/{id}/continuity-records` | Update accumulated character/prop/location state |
| `POST /v1/projects/{id}/elements` | Create an Element and initial version |
| `POST /v1/elements/{id}/versions` | Add an immutable asset version |
| `POST /v1/shots/{id}/prompts:compile` | Compile and validate prompt candidates |
| `POST /v1/prompts/{id}:approve` | Approve an exact prompt hash |
| `POST /v1/generations` | Submit an image/video generation request |
| `GET /v1/jobs/{id}` | Read state, attempts, cost, and artifacts |
| `POST /v1/jobs/{id}:cancel` | Request cooperative cancellation |
| `POST /v1/artifacts/{id}/reviews` | Record review decision and notes |
| `POST /v1/projects/{id}/cloud-session` | Explicitly switch to cloud and request compute |
| `POST /v1/cloud-sessions/{id}:drain` | Switch toward local and drain work |
| `GET /v1/cloud-sessions/{id}` | Read provisioning, health, usage, and teardown |
| `POST /v1/timelines/{id}/exports` | Create a delivery job |

Example generation request:

```json
{
  "shot_id": "shot_S045B",
  "prompt_version_id": "prompt_01J...",
  "workflow_release_id": "h3-ref2va-film-v1",
  "execution": "self_hosted_runpod",
  "candidate_count": 2,
  "max_attempts": 2,
  "budget_limit_usd": 25.00,
  "parameters": {
    "width": 1344,
    "height": 768,
    "fps": 24,
    "frame_count": 124,
    "seed": 1101
  }
}
```

Return `202 Accepted` with a job ID. The server derives frame-count validity, model bindings, and reference order from the approved workflow; clients cannot inject arbitrary graph JSON.

### 15. Reliability and recovery

#### 15.1 Job states

```text
draft → validating → waiting_for_cloud → queued → provisioning → running
      → uploading → succeeded
      → review_required
      → failed_retryable → queued
      → failed_permanent / cancelled
```

A job row stores the idempotency key, attempt number, provider request ID, Pod ID, ComfyUI prompt ID, lease owner, heartbeat, input hashes, output hashes, and error class.

#### 15.2 Failure policy

- Use at-least-once execution with idempotent submission and artifact commit. Deduplicate on project, request key, prompt hash, workflow, and attempt policy.
- Retry only transient network, rate-limit, capacity, and provider errors with exponential backoff and jitter.
- Do not automatically retry invalid prompts, rights failures, moderation blocks, insufficient quota, checksum mismatch, or deterministic workflow validation errors.
- Reconcile expired leases by querying the provider/ComfyUI before resubmitting, preventing duplicate paid generation.
- Mark outputs immutable only after upload and checksum verification. Use temporary keys for partial uploads.
- Heartbeat running jobs and surface stalled progress separately from model execution time.
- On Pod loss, retain the request, input hashes, provider IDs, and last checkpoint; recover outputs from the volume before starting a replacement Pod.
- Never delete a network volume through the ordinary cloud-session teardown path.

### 16. Security, rights, and governance

- Enforce SSO/MFA for operators, project-scoped RBAC, and least-privilege service accounts.
- Separate roles for director, editor, prompt operator, cloud operator, reviewer, and administrator.
- Store provider and RunPod credentials in a secrets manager; inject short-lived references at runtime and redact logs.
- Use TLS, authenticated service-to-service calls, private inference ports, and signed artifact URLs.
- For remote media URLs, apply domain allowlists, redirect limits, connection/read timeouts, byte limits, decoded dimension limits, media-duration limits, and SSRF protection.
- Scan uploaded files and custom-node packages. Build custom nodes only from reviewed, pinned source revisions.
- Keep immutable audit events for prompt changes, rights approvals, model releases, cloud actions, exports, and deletions.
- Record consent for real-person image and voice use, permitted territories, duration, revocation process, and project scope.
- Review the MiniMax H3 and H3 Image Community Licenses before downloading or serving weights. The reviewed MiniMax documentation identifies excluded territories requiring separate authorization; legal approval is a deployment gate.
- Store model source, revision, license snapshot, and required attribution with each model manifest.
- Apply provider content policies and the project's safety policy before and after generation. Keep moderation failures visible for authorized review without exposing sensitive prompts broadly.

### 17. Observability and budgets

Use a trace ID spanning the web request, LLM call, prompt version, cloud session, Pod, ComfyUI prompt, upload, review, and export.

Track:

- Queue wait, Pod provisioning time, model-load time, warm inference latency, and upload time.
- GPU seconds, hosted API usage, storage use, and cost per project/scene/shot.
- Attempt count, retry class, provider errors, OOMs, orphan jobs, and reconciliation results.
- Accepted candidates divided by generated candidates, and cost per accepted second.
- Prompt-audit failures by section and model release.
- Quality scores and regression results by workflow release.

Logs contain IDs, hashes, timings, and error classes. Prompt and media access follows project permissions; secrets and signed URLs are never logged.

Suggested initial service objectives, to be calibrated after measurement:

- 99.9% control-plane API availability.
- 100% of accepted artifacts have a complete provenance manifest.
- 100% of cloud create/start actions map to an authorized cloud session.
- No committed job remains without a terminal state after reconciliation.
- Alert when idle cloud time, job failure rate, or project burn rate crosses configured thresholds.

### 18. Deployment runbook

#### 18.1 Initial preparation

1. Obtain legal approval for H3/H3 Image weights and all hosted providers in the operating territory.
2. Create production object storage, PostgreSQL, Redis, secrets, and observability.
3. Create a RunPod Secure Cloud network volume in a data center with the required GPU capacity.
4. Upload approved model files and manifests through the S3-compatible API; verify SHA-256 hashes.
5. Build a container with pinned ComfyUI, custom nodes, Python/CUDA dependencies, FFmpeg/FFprobe, worker, and gateway. Exclude model weights from the image.
6. Add qualified H3 Image, Ref2VA, and optional FL2VA workflow releases to the volume and registry.
7. Create a RunPod template referencing the pinned image, network volume, private ports, environment schema, and shutdown behavior.
8. Configure provider profiles and model identifiers without putting secrets in project records.

#### 18.2 Pod startup checks

The container entrypoint must:

1. Validate required environment variables and secret references.
2. Verify `/workspace` is the expected network volume.
3. Check free disk space and volume writability using a job-specific test path.
4. Verify model and workflow hashes against the release manifest.
5. Start ComfyUI on a private address with the approved model-path configuration.
6. Wait for `/system_stats`, model enumeration, and workflow validation to succeed.
7. Run a lightweight health check; run a full generation smoke test only on a new release or explicit operator request.
8. Start the authenticated worker gateway and mark the Pod `READY` only after all checks pass.

Missing weights or mismatched hashes fail provisioning. Startup does not fetch a mutable latest model or custom node.

#### 18.3 First end-to-end acceptance run

1. In local mode, create a project and verify that no Pod is created.
2. Generate an outline and one scene through the configured OpenAI-compatible endpoint; validate the JSON and exact revision history.
3. Create one authorized character, one location, and one prop as versioned Elements.
4. Generate and approve an H3 Image character plate and location keyframe through the chosen hosted or self-hosted route.
5. Build shot `S045B` with dialogue, acting beats, first-frame blocking, field of view, lighting, and reference order.
6. Compile and audit the prompt; confirm stale references and malformed frame counts are rejected.
7. Submit Ref2VA in local mode and verify its state is `waiting_for_cloud` and RunPod create/start calls are zero.
8. Switch to cloud. Verify one Pod is created from the pinned template and reaches `READY` without downloading models.
9. Run the H3 Ref2VA ComfyUI graph. Confirm an MP4 with the expected dimensions, 24 FPS video, duration grid, and stereo audio.
10. Verify the artifact, proxy, prompt, workflow, model hashes, seed, references, and costs are visible in review.
11. Export a short timeline with captions and separate audio; run media QC.
12. Switch to local. Verify dispatch stops, artifacts finish uploading, the Pod terminates, and the network volume remains.

#### 18.4 Shutdown and disaster recovery

- Daily: reconcile jobs, back up PostgreSQL, verify object-storage replication/versioning, and report idle Pods.
- Weekly: restore-test metadata and a representative project, review orphaned volume data, and rotate operational credentials as required.
- On Pod loss: create a replacement from the same template, attach the same volume, verify hashes, reconcile ComfyUI/provider IDs, and resume only safe jobs.
- On volume migration: copy to the destination, compare manifests and checksums, update the template, run smoke tests, then retire the source through a separate approved operation.

### 19. Testing strategy

| Test layer | Required coverage |
|---|---|
| Unit | Prompt normalization, asset IDs, frame grid, sizing, state machines, retries, budget checks |
| Schema | Every LLM task, provider request/response, partial MiniMax failures, malformed payloads |
| Contract | OpenAI-compatible chat, GPT Image, MiniMax Images, RunPod, ComfyUI queue/history/WebSocket |
| Workflow | Pinned H3 Image/Ref2VA/FL2VA graphs, bindings, model hashes, reference ordering |
| Security | RBAC, SSRF, path traversal, malicious media, secret redaction, public-port restrictions |
| Failure injection | Pod loss, expired lease, duplicate webhook, timeout, OOM, partial upload, full volume |
| Quality | Golden prompts, fixed seeds, identity, optics, acting, audio, continuity, release regression |
| End to end | Local no-Pod guarantee, cloud provisioning, generation, review, export, drain, termination |

The local no-Pod guarantee needs an automated authorization test that mocks RunPod and asserts zero create/start calls for every local-mode UI and API generation path.

### 20. Delivery formats and provenance

A final delivery package should contain:

- Picture master in the required mezzanine codec and a smaller H.264/H.265 viewing copy.
- Original generated clips and approved keyframes as immutable sources.
- Stereo mix and optional dialogue, effects, and music stems.
- SRT/VTT captions and transcript with timecodes.
- OpenTimelineIO and EDL/FCPXML interchange as required by the editorial pipeline.
- Color-space, frame-rate, dimensions, loudness, and checksum report.
- `manifest.json` linking project, story revision, shots, prompt versions, models, workflows, references, rights records, reviews, and exports.

Example artifact provenance fields:

```json
{
  "artifact_id": "art_01J...",
  "sha256": "<hex>",
  "source_shot": "shot_S045B",
  "prompt_version": "prompt_01J...",
  "provider": "comfyui_runpod",
  "model": "MiniMax-H3-Ref2VA",
  "model_manifest": "h3-comfy-production-v1",
  "workflow_release": "h3-ref2va-film-v1",
  "comfyui_version": "<pinned-version>",
  "parameters": {"width": 1344, "height": 768, "fps": 24, "frame_count": 124, "seed": 1101},
  "references": [
    {"asset_version": "char_kel_v9", "role": "identity", "connection_tag": "<Picture 1>", "sha256": "<hex>"},
    {"asset_version": "loc_warehouse_night_v2", "role": "location", "connection_tag": "<Picture 2>", "sha256": "<hex>"}
  ],
  "post_processing": [],
  "rights_review": "rights_01J...",
  "creative_review": "review_01J..."
}
```

### 21. Implementation phases

The application build is decomposed into ten standalone phase documents under `docs/implementation/`:

| Phase | Implementation document |
|---:|---|
| 00 | [Foundation and architecture](docs/implementation/00_FOUNDATION.md) |
| 01 | [Design system and application shells](docs/implementation/01_DESIGN_SYSTEM_AND_SHELLS.md) |
| 02 | [Projects, Elements, and Assets](docs/implementation/02_PROJECTS_ELEMENTS_AND_ASSETS.md) |
| 03 | [Story, knowledge packs, and AI Director](docs/implementation/03_STORY_KNOWLEDGE_AND_AI_DIRECTOR.md) |
| 04 | [RunPod and ComfyUI execution](docs/implementation/04_RUNPOD_COMFYUI_EXECUTION.md) |
| 05 | [Image Studio and pre-production](docs/implementation/05_IMAGE_STUDIO.md) |
| 06 | [Video, audio, and motion](docs/implementation/06_VIDEO_AUDIO_MOTION.md) |
| 07 | [Cinema Studio and Canvas](docs/implementation/07_CINEMA_STUDIO_AND_CANVAS.md) |
| 08 | [Review, editorial, and delivery](docs/implementation/08_REVIEW_EDITORIAL_AND_DELIVERY.md) |
| 09 | [Production hardening and launch](docs/implementation/09_PRODUCTION_HARDENING_AND_LAUNCH.md) |

Start with the [implementation index](docs/implementation/README.md). Each phase contains dependencies, deliverables, implementation instructions, and an acceptance gate. A phase is complete only after its gate passes in a clean environment.

### 22. Acceptance checklist

- [ ] Local mode supports the complete writing, asset, planning, and editorial workflow.
- [ ] Every AI task receives a scoped, versioned knowledge pack ordered from stable project rules to the current shot.
- [ ] Breakdown, image, and video agents receive only their allowed records and produce schema-valid outputs.
- [ ] The numbered project exchange tree round-trips without duplicate records or overwritten versions.
- [ ] A representative pilot scene passes on the pinned models before batch production.
- [ ] Locked changes compute downstream impact, mark dependents stale, and preserve an audit trail.
- [ ] No local-mode action can create or start a Pod.
- [ ] Cloud mode provisions only from a pinned template in the volume's data center.
- [ ] H3/H3 Image weights persist on the network volume and are hash-verified.
- [ ] ComfyUI workflows are versioned, allowlist-patched, and reproducible.
- [ ] Ref2VA uses Ref2VA weights and ordered image/video/audio references.
- [ ] H3 Image and GPT Image use structured parameters and separate provider adapters.
- [ ] OpenAI-compatible story/prompt providers use configurable base URLs, models, schemas, and secrets.
- [ ] Elements, states, versions, descriptors, media, and rights are managed on Canvas.
- [ ] Shot cards contain Material, Direction, Camera, Edit, and Execution data.
- [ ] Image, video, and acting prompts remain separate and pass pre-send audits.
- [ ] Prompt repairs patch failed sections without losing approved content.
- [ ] Jobs are idempotent, leased, recoverable, budget-limited, and fully audited.
- [ ] Generated media passes automated QC and human creative review.
- [ ] Cloud teardown drains uploads and terminates compute while preserving the volume.
- [ ] Final exports include media, captions, timeline interchange, checksums, rights, and provenance.

### 23. Official technical references

- [MiniMax: Run and self-host H3](https://platform.minimax.io/docs/guides/local-deploy-h3) — H3-Base, ComfyUI versions, Ref2VA/FL2VA weights, reference limits, native output, and serving constraints.
- [MiniMax: Image generation guide](https://platform.minimax.io/docs/guides/image-generation) — H3 Image generation/edit endpoints, reference images, sizing, streaming, and partial failures.
- [MiniMax H3 Image model repository](https://github.com/MiniMax-AI/MiniMax-H3-Image) — open-weight image model and official prompt resources.
- [RunPod: H3 Image on RunPod with ComfyUI](https://www.runpod.io/blog/minimax-h3-image-runpod-comfyui) — reference ComfyUI H3 Image deployment and file layout.
- [RunPod: Network volumes](https://docs.runpod.io/storage/network-volumes) — persistent storage, Pod attachment, data-center constraints, and storage lifecycle.
- [RunPod: S3-compatible API](https://docs.runpod.io/storage/s3-api) — uploading without compute, path mapping, multipart uploads, and compatibility limits.
- [RunPod: Manage Pods](https://docs.runpod.io/pods/manage-pods) — create, start, stop, terminate, update, logs, and data-preservation behavior.
- [ComfyUI: Model files and extra model paths](https://docs.comfy.org/basic-concepts/models) — model directories and `extra_model_paths.yaml`.
- [ComfyUI: Server routes](https://docs.comfy.org/development/comfyui-server/comms_routes) — `/prompt`, `/history`, `/queue`, `/ws`, uploads, and system routes.
- [OpenAI: Image generation guide](https://platform.openai.com/docs/guides/image-generation) — GPT Image generation, edits, Responses API, output controls, and error handling.

Model capabilities, licenses, provider parameters, and prices change. Deployment qualification must use the linked official documentation and pinned versions rather than mutable defaults.
