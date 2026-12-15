# TechLIT AI Movie Studio

Production architecture and phased implementation guide for an AI filmmaking studio using MiniMax H3 Ref2VA/FL2VA, MiniMax H3 Image, GPT Image, OpenAI-compatible language endpoints, ComfyUI, RunPod, and persistent network-volume storage.

## Repository layout

- `AI_MOVIE_STUDIO.md` — system architecture, workflows, security, storage, and delivery design.
- `docs/implementation/` — one implementation document per phase.
- `apps/web` — Next.js control-plane UI.
- `apps/api` — FastAPI control-plane API.
- `apps/worker` — durable job worker.
- `packages/` — shared contracts, configuration, UI primitives, prompt compiler, and Python policy package.
- `infra/compose` — local PostgreSQL, Redis, and object storage.

## Phase 00 commands

```bash
corepack enable
corepack pnpm install --frozen-lockfile

if ! command -v uv >/dev/null 2>&1; then
  mkdir -p .tools
  curl -fL https://github.com/astral-sh/uv/releases/latest/download/uv-x86_64-unknown-linux-gnu.tar.gz \
    -o .tools/uv.tar.gz
  tar -xzf .tools/uv.tar.gz --strip-components=1 -C .tools
  export PATH="$PWD/.tools:$PATH"
fi

uv venv --seed .venv
source .venv/bin/activate
uv pip install -e ./packages/techlit-common -e './apps/api[dev]' -e './apps/worker[dev]'
corepack pnpm contracts:generate
corepack pnpm lint
corepack pnpm typecheck
corepack pnpm build
corepack pnpm test
```

Start local infrastructure when Docker is available:

```bash
docker compose --env-file infra/compose/.env.example -f infra/compose/docker-compose.yml up -d
cp infra/compose/.env.example .env
```

Run the applications:

```bash
corepack pnpm --filter @techlit/api migrate
corepack pnpm dev
```

The web app runs on `http://127.0.0.1:3000`; the API runs on `http://127.0.0.1:8000`.

## Phase 00 behavior implemented

- Strict provider allowlist: H3 Image, GPT Image, H3 Ref2VA, and H3 FL2VA.
- OpenAI-compatible text provider configuration kept separate from media generation.
- Managed RunPod template `bii5d425kp`, 20-minute cleanup policy, explicit cloud sessions, and zero Pod create/start calls in local mode.
- Civitai LoRA import validation for `civitai.red`, license confirmation, and network-volume manifest creation.
- Durable job envelope, idempotency, state transitions, local `waiting_for_cloud` behavior, artifact checksums, and downloadable artifacts.
- OpenAPI export and TypeScript contract package.
