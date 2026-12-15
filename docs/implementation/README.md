# TechLIT AI Movie Studio — Implementation Phases

This directory is the build plan for the application defined in [AI_MOVIE_STUDIO.md](../../AI_MOVIE_STUDIO.md). Each phase has one standalone implementation file, explicit dependencies, deliverables, and an acceptance gate.

## Approved model boundary

Use only:

- **OpenAI-compatible language-model endpoints** for story, screenplay, translation, structured planning, prompt generation, and auditing.
- **MiniMax H3 Image** for still generation and editing through ComfyUI or the MiniMax Images API.
- **GPT Image** for complementary still generation and editing through the OpenAI Images API.
- **MiniMax H3 Ref2VA** for reference-driven video, motion guidance, dialogue, voice references, and synchronized audio.
- **MiniMax H3 FL2VA** for exact first/last-frame video.

The registry rejects every other model ID. `higgsfield.md` and `screenshots/` define product behavior and visual design only. FFmpeg/FFprobe handle deterministic post-processing and validation.

## Phase order

| Phase | Document | Build result |
|---:|---|---|
| 00 | [Foundation and architecture](00_FOUNDATION.md) | Runnable monorepo, local infrastructure, provider allowlist, base contracts, and CI |
| 01 | [Design system and application shells](01_DESIGN_SYSTEM_AND_SHELLS.md) | Responsive main and Cinema Studio shells with shared components and navigation |
| 02 | [Projects, Elements, and Assets](02_PROJECTS_ELEMENTS_AND_ASSETS.md) | Projects, versioned Elements, reference media, folders, favorites, trash, and global asset hub |
| 03 | [Story, knowledge packs, and AI Director](03_STORY_KNOWLEDGE_AND_AI_DIRECTOR.md) | Bibles, locked script, shot cards, scoped LLM agents, prompt workbench, and change control |
| 04 | [RunPod and ComfyUI execution](04_RUNPOD_COMFYUI_EXECUTION.md) | Cloud-only Pod lifecycle, persistent models, workflow registry, durable jobs, and output upload |
| 05 | [Image Studio and pre-production](05_IMAGE_STUDIO.md) | H3/GPT Image composer, Cast Builder, Location Builder, edits, and image inspector |
| 06 | [Video, audio, and motion](06_VIDEO_AUDIO_MOTION.md) | Ref2VA/FL2VA creation, motion references, native audio, voice tools, and video inspector |
| 07 | [Cinema Studio and Canvas](07_CINEMA_STUDIO_AND_CANVAS.md) | Project composer, `@Element` compilation, node workflows, sequence production, and pilot gate |
| 08 | [Review, editorial, and delivery](08_REVIEW_EDITORIAL_AND_DELIVERY.md) | Review, comments, timeline, deterministic finishing, captions, exports, and provenance |
| 09 | [Production hardening and launch](09_PRODUCTION_HARDENING_AND_LAUNCH.md) | Security, SLOs, recovery, regression suites, launch runbook, and operational acceptance |

Complete phases in order. Later phases can begin design work early, but their acceptance gate requires every dependency listed in their document.

## Source-to-implementation map

| Design reference | Implemented behavior | Phase |
|---|---|---:|
| `03`–`08` | Global navigation, quick launch, profile, workspace usage, and account menu | 01 |
| `09`–`16` | Image history, bottom composer, references, Elements, batch controls, live estimate, and detail inspector | 05 |
| `17`–`23` | Video control rail, preset drawer, start/end frames, multi-shot, native audio, and result player | 06 |
| `24`–`26` | Script/voice workspace, voice details, advanced controls, waveform results, and download | 06 |
| `27`–`29` | Cinema home, project creation, project sidebar, asset workspace, and mode switch | 01, 07 |
| `31`–`32` | Eight-step Cast Builder and three-panel character sheets using H3 Image | 05 |
| `33`–`40` | Element creation from cards, multi-angle tray, metadata, categories, filters, import, and folders | 02 |
| `36` | Location composer with color reference and camera controls using H3 Image | 05 |
| `41`–`42` | `@Element` autocomplete, inline chips, and synchronized reference tray | 07 |
| `43`–`45` | Video inspector, recreate/reference/download, edit actions, and post-process dialog | 06, 08 |
| `47`–`48` | Global Assets buckets, media filters, profile usage, and cost ledger | 02, 09 |
| `01`–`02` | Plan/usage presentation patterns, adapted to workspace budgets rather than model-specific subscriptions | 09 |

## Engineering rules for every phase

1. Keep metadata in PostgreSQL and media in versioned object storage; the RunPod volume holds model weights and active cloud job data.
2. Preserve immutable versions for scripts, Bibles, Elements, prompts, workflows, reviews, and exports.
3. Build provider capability schemas before building composer controls. The UI must not offer unsupported settings.
4. Reserve estimated cost before generation and reconcile actual cost after completion.
5. Return `202 Accepted` for asynchronous generation and render an optimistic processing card.
6. Require rights and license checks before generation or publishing.
7. Record prompt, model, workflow, parameters, references, hashes, and source revisions for every output.
8. Add unit, API, integration, accessibility, and end-to-end coverage appropriate to the phase.
9. Update the phase file when an implementation decision changes its contract.
10. Do not mark a phase complete until its acceptance gate passes in a clean environment.

## Suggested route map

```text
/                         Workspace home and quick launch
/image                    Image Studio
/video                    Video Studio
/audio                    Dialogue, voice, and audio workspace
/assets                   Global Assets
/studio                   Cinema Studio home
/p/[projectSlug]          Project asset workspace and composer
/p/[projectSlug]/brief    Project Constitution and brief
/p/[projectSlug]/story    Story Bible and locked script
/p/[projectSlug]/shots    Breakdown and shot cards
/p/[projectSlug]/elements Elements registry
/p/[projectSlug]/canvas   Visual workflow Canvas
/p/[projectSlug]/timeline Editorial timeline
/p/[projectSlug]/settings Providers, rights, budget, and cloud policy
/jobs                     Generation and cloud-session operations
/settings                 Workspace, members, providers, usage, and audit
```

Use stable record UUIDs in API payloads and preview query parameters. Project slugs are for routing only; renaming a project must not break saved links or lineage.
