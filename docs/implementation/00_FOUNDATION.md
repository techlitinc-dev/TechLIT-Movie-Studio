# Phase 00 — Foundation and architecture

## Objective

Create a runnable, testable application foundation with an explicit provider allowlist, local control plane, durable metadata, and a clean path to on-demand RunPod execution.

## Dependencies

- Approved architecture in `AI_MOVIE_STUDIO.md`.
- Linux development machine with Docker, Node.js LTS, Python 3.12, and Git.
- Development object storage, PostgreSQL, and Redis; use local containers for development and managed services for production.
- Provider accounts and license review may proceed in parallel, but no model download occurs in this phase.

## Deliverables

- Monorepo and development toolchain.
- Web, API, and worker applications that start locally.
- PostgreSQL migrations and typed API contracts.
- Redis-backed job envelope and idempotency middleware.
- S3-compatible artifact storage abstraction.
- OpenAI-compatible text provider configuration and strict media-model allowlist.
- CI for lint, type checks, unit tests, migrations, and build.
- Local-mode policy proving that no RunPod create/start call is reachable.

## 1. Create the repository structure

```text
apps/
  web/                    Next.js/React application
  api/                    FastAPI control-plane API
  worker/                 Queue consumers and media jobs
packages/
  contracts/              Shared JSON Schema/OpenAPI-generated TypeScript types
  ui/                     Tokens and accessible React primitives
  config/                 Typed environment parsing and shared defaults
  prompt-compiler/        Versioned deterministic compiler interfaces
infra/
  compose/                Local PostgreSQL, Redis, object storage, mail test tools
  migrations/             PostgreSQL migrations
  runpod/                 Pinned cloud image and template notes
workflows/
  comfy/                  UI/API workflow releases and binding maps
docs/
  implementation/         This phase set
tests/
  contract/               Provider and internal API contract tests
  e2e/                    Browser workflows
```

Use `pnpm` workspaces for TypeScript and `uv` for Python. Pin Node, Python, package-manager, and base-image versions in `.tool-versions` or equivalent. Generate lockfiles in this phase and require frozen lockfiles in CI.

Add root scripts with these final names:

```json
{
  "scripts": {
    "dev": "run the web, API, and worker development processes",
    "build": "build every application and package",
    "lint": "lint every application and package",
    "typecheck": "run TypeScript and Python static checks",
    "test": "run unit and integration suites",
    "test:e2e": "run browser acceptance tests"
  }
}
```

Replace the placeholder descriptions with actual process commands during scaffolding. Keep one canonical command per operation.

## 2. Implement configuration and secrets

Parse configuration at process startup and fail on invalid values. Use secret references in configuration; resolve actual values only inside server processes.

| Variable | Purpose |
|---|---|
| `APP_ENV` | `development`, `test`, or `production` |
| `DATABASE_URL_SECRET` | Secret reference for PostgreSQL |
| `REDIS_URL_SECRET` | Secret reference for Redis |
| `OBJECT_STORAGE_ENDPOINT` | Artifact storage endpoint |
| `OBJECT_STORAGE_BUCKET` | Project artifact bucket |
| `OBJECT_STORAGE_CREDENTIALS_SECRET` | Secret reference for artifact storage |
| `STORY_LLM_BASE_URL` | OpenAI-compatible provider base URL ending in `/v1` |
| `STORY_LLM_API_KEY_SECRET` | Secret reference for text provider |
| `STORY_LLM_MODEL` | Approved text-model identifier supplied by that provider |
| `OPENAI_API_KEY_SECRET` | Secret reference for GPT Image |
| `GPT_IMAGE_MODEL` | Approved GPT Image deployment identifier |
| `MINIMAX_API_BASE_URL` | Optional hosted MiniMax base URL |
| `MINIMAX_API_KEY_SECRET` | Secret reference for hosted MiniMax |
| `RUNPOD_API_KEY_SECRET` | Secret reference for RunPod control plane |
| `RUNPOD_TEMPLATE_ID` | Managed MiniMax template; production default `bii5d425kp` |
| `RUNPOD_NETWORK_VOLUME_ID` | Persistent model/job volume created or reused by the managed template |
| `RUNPOD_DATACENTER_ID` | Required volume/GPU data center |
| `CIVITAI_ALLOWLIST` | LoRA URL host allowlist; production includes `civitai.red` |
| `CIVITAI_API_KEY_SECRET` | Optional secret reference for permitted LoRA downloads |
| `DEFAULT_EXECUTION_MODE` | Always `local` for a new project |

Never expose variables containing credentials through a public/browser environment prefix. Add startup tests that reject missing secret references, unknown provider models, or a non-local default mode.

## 3. Establish the provider registry

Use stable internal IDs independently of vendor display names:

```json
{
  "media_models": {
    "minimax_h3_image": {
      "modality": "image",
      "adapters": ["comfyui_h3_image", "minimax_images"],
      "enabled": true
    },
    "gpt_image": {
      "modality": "image",
      "adapters": ["openai_images"],
      "enabled": true
    },
    "minimax_h3_ref2va": {
      "modality": "video_audio",
      "adapters": ["comfyui_h3_ref2va"],
      "enabled": true
    },
    "minimax_h3_fl2va": {
      "modality": "video_audio",
      "adapters": ["comfyui_h3_fl2va"],
      "enabled": true
    }
  }
}
```

Every adapter declares capabilities such as references, dimensions, duration, batch size, native audio, masks, and streaming. The API exposes only the intersection of model, adapter, workflow, and project policy capabilities. Reject unknown IDs in the service layer even if a caller bypasses the UI.

The text provider is a separate registry entry with protocol `openai_chat_completions`, base URL, model, timeout, token limit, and secret reference. Do not place it in the image/video picker.

## 4. Create base persistence

Implement migrations for:

- `workspace`, `membership`, and `role_grant`.
- `project`, `project_settings`, and `project_budget`.
- `record_revision` for immutable version metadata.
- `provider_profile` and `model_release` without plaintext secrets.
- `generation_job`, `job_attempt`, and `job_event`, including `lora_import` jobs.
- `artifact`, `artifact_blob`, and `artifact_lineage`.
- `cost_reservation` and `cost_ledger_entry`.
- `audit_event` with actor, action, target, request ID, timestamp, and safe metadata.

All business tables include workspace/project scope where applicable. Add foreign keys, created/updated timestamps, and indexes for project feeds, job state, idempotency keys, and artifact checksums.

Use this job envelope:

```json
{
  "job_id": "uuid",
  "workspace_id": "uuid",
  "project_id": "uuid",
  "kind": "story | image | video | postprocess | export",
  "state": "draft",
  "idempotency_key": "client-generated-unique-key",
  "request": {},
  "policy_snapshot": {},
  "trace_id": "uuid"
}
```

State transitions occur through one service function that validates the transition and writes `job_event` in the same transaction.

## 5. Build the local control plane

1. Add health endpoints `/health/live`, `/health/ready`, and `/version`.
2. Add OpenAPI generation from FastAPI and generate TypeScript clients into `packages/contracts`.
3. Add request IDs and structured JSON logs to API and worker.
4. Add Redis queue producers/consumers with visibility timeouts and heartbeats.
5. Add an object-storage client with multipart upload, checksum, signed download, and temporary-key commit.
6. Add an API error format with `code`, `message`, `request_id`, and safe `details`.
7. Add an audit middleware for authenticated mutations.
8. Add development seed data for one workspace, one local-mode project, and one test user.

## 6. Enforce execution mode at the lowest layer

Create a `CloudAuthorizer` used by every RunPod create/start method:

```text
require project.desired_mode == cloud
require cloud_session.status in [requested, provisioning, ready, busy]
require actor has cloud:execute
require budget and license preflight pass
require idempotency key
```

Keep RunPod SDK calls behind a `RunPodGateway` interface. In local development use a fake gateway that records calls. Add tests for UI submission, direct API submission, worker retry, reconciliation, and cloud-session resume; all must produce zero create/start calls while local.

## 7. Add CI and development instructions

CI must:

1. Install with frozen lockfiles.
2. Start disposable PostgreSQL, Redis, and object storage.
3. Apply migrations from an empty database and test downgrade/recovery where supported.
4. Run formatting checks, lint, type checks, unit tests, and contract tests.
5. Build all apps and packages.
6. Run the local no-Pod policy test.
7. Upload coverage and build reports as CI artifacts without credentials.

The root README or contributor guide should document the final `pnpm dev`/API/worker commands, seeded login, migration command, test command, and how to connect a development OpenAI-compatible endpoint.

## Acceptance gate

- [ ] A clean checkout starts web, API, worker, PostgreSQL, Redis, and object storage using documented commands.
- [ ] CI passes from an empty environment.
- [ ] OpenAPI and shared frontend types are generated from one contract.
- [ ] Only the four approved media routes can be returned by provider discovery.
- [ ] Unknown model IDs fail server-side validation.
- [ ] Local generation creates a persistent request and never calls RunPod create/start.
- [ ] Secrets are absent from browser bundles, logs, database provider profiles, and test snapshots.
- [ ] A sample artifact can be uploaded, checksummed, committed, and downloaded through a signed URL.
- [ ] The phase is merged with lockfiles, migrations, tests, and run instructions.
