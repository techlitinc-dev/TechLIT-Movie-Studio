# Phase 04 — RunPod and ComfyUI execution

## Objective

Run approved H3 workflows on RunPod Pods created only by an explicit cloud session, with persistent network-volume models, versioned ComfyUI graphs, durable jobs, and verified artifact upload.

## Dependencies

- Phases 00–03.
- Legal approval for H3/H3 Image in the operating territory.
- RunPod Secure Cloud account, network volume, S3 credentials, and control-plane credential.
- A data center offering both the volume and required GPU capacity.
- Approved ComfyUI H3 Image, Ref2VA, and optional FL2VA workflow templates.

## Deliverables

- Persistent model manifests and pinned cloud image.
- RunPod template attached to the network volume.
- Cloud-mode state machine and budget controls.
- Workflow registry and allowlisted graph patching.
- ComfyUI worker with progress, recovery, cancellation, and output manifests.
- Readiness, smoke, failure, and teardown runbooks.

## 1. Prepare the managed RunPod template and network volume

Configure the RunPod hub template with ID `bii5d425kp` for MiniMax self-hosting. The template provisions a Pod and persistent network volume, downloads the approved model cache into the volume, and removes the Pod after 20 minutes without active use. A later cloud session creates a new Pod against the same volume rather than recreating or re-downloading the model cache.

Store the template ID and its pinned template revision/digest in deployment configuration. Poll RunPod Pod and network-volume state before acting on the 20-minute cleanup assumption; the controller must reconcile whether a session still has a live Pod, a stopped Pod, or no Pod.

```text
/workspace/
  models/
    diffusion_models/
      minimax_h3_ref2va_pruned_int8_convrot.safetensors
      minimax_h3_fl2va_pruned_int8_convrot.safetensors
      minimax_h3_image_pruned_int8_convrot.safetensors
    text_encoders/
      <only the exact encoder files named by approved workflow releases>
    vae/
      minimax_h3_video_vae_fp16.safetensors
      minimax_h3_audio_vae_fp32.safetensors
      minimax_h3_image_vae_fp16.safetensors
    loras/
      <only explicitly approved optional H3 workflow LoRAs>
  model-manifests/<release>.json
  workflow-releases/<release>/
  inputs/<project>/<job>/
  jobs/<project>/<job>/
  cache/
```

Do not assume H3 Image and H3 video share a text encoder unless both pinned workflows name the same file and revision. Model downloads are provisioning tasks performed before ordinary application startup, not a request-time fallback.

### Import user-selected Civitai LoRAs

Add a `LoRA Import` job that runs while the managed Pod is active:

1. The UI accepts a Civitai LoRA URL. The backend restricts URL hosts to the configured Civitai allowlist, starting with `civitai.red`.
2. The requester enters a display name, intended H3 workflow, strength/default notes, and license confirmation. Real-person, prohibited-content, and unclear-license records are rejected.
3. The worker resolves the download URL, optionally authenticates with a configured Civitai secret, streams bytes directly to the network-volume LoRA directory using a temporary filename, and verifies the file with an integrity hash when the source supplies one.
4. The completed file receives a stable versioned name, a sidecar manifest with source URL, source revision, fetched timestamp, checksum, bytes, uploader, license confirmation, and intended role.
5. The model release is marked `draft` until a pilot test passes; production approval records ComfyUI version, workflow, strength, source revisions, and quality comparison.
6. Failed or rejected imports are removed from the volume. An import never overwrites an approved LoRA.

The UI lists imported LoRAs with source, license status, workflow compatibility, version, and approval state. Selecting one in the image/video workflow binds the exact manifest version; a bare filename is never sufficient.

Each model manifest records source repository, upstream revision, file path, bytes, SHA-256, license snapshot, approved ComfyUI release, and qualification result.

## 2. Build and pin the cloud image

Use a single application container with:

- Linux, compatible NVIDIA/CUDA runtime, Python 3.12, FFmpeg, and FFprobe.
- A pinned ComfyUI release supporting both image and video workflows. ComfyUI `0.45.0` is the minimum documented H3 Image baseline; qualify and pin the actual patch release.
- Reviewed custom-node source revisions and frozen Python dependencies.
- TechLIT worker, authenticated gateway, uploader, and health checks.
- No model weights and no runtime package installation.

Set `extra_model_paths.yaml`:

```yaml
techlit_models:
  base_path: /workspace/models/
  diffusion_models: diffusion_models/
  text_encoders: text_encoders/
  loras: loras/
  vae: vae/
```

Build, scan, sign, and push the image to the approved registry. Record its immutable digest in the RunPod template and model release.

## 3. Register ComfyUI workflows

A workflow release contains:

- `workflow.ui.json` for artist editing.
- `workflow.api.json` for server execution.
- `bindings.json` for semantic input to stable node ID/field mapping.
- `manifest.json` for ComfyUI, custom nodes, models, supported controls, and tests.
- Golden inputs/outputs and approval state.

Start with:

- `h3-image-t2i-v1`.
- `h3-image-edit-v1`.
- `h3-ref2va-film-v1`.
- `h3-fl2va-keyframes-v1` when exact keyframes are enabled.

Only allowlisted bindings can be changed. Reject arbitrary graph JSON, unknown nodes, host paths, unapproved models, or mismatched hashes.

For H3 Image, preserve the qualified 6-step/CFG 1 baseline and no-negative-prompt behavior. For Ref2VA, enforce ordered image/video/audio roles and the selected template's limits. The documented baseline accepts up to 9 images, 3 videos, and 3 audio clips.

For H3 video, validate 24 FPS, 768-pixel short edge, dimensions aligned to 32, and the `17k + 5` frame grid. Native 16:9 uses `1344 × 768`. The open H3-Base workflow does not provide the hosted 2K regeneration component; label any later scaling as post-processing.

## 4. Implement cloud-session authorization

State machine:

```text
local → cloud_requested → preflight → provisioning → starting → ready → busy
ready/busy → draining → syncing → terminating → local
any provisioning state → failed
```

The `RunPodController` calls create/start only when:

- The user explicitly switched the project to cloud.
- A valid cloud session and idempotency key exist.
- Actor has `cloud:execute`.
- Rights, license, budget, volume, workflow, and GPU preflight pass.
- No duplicate active Pod exists for the session.

Submitting a generation in local mode creates `waiting_for_cloud`. It cannot change mode implicitly.

Create Pods from the managed RunPod template `bii5d425kp` or attach the user-selected existing Pod from cloud settings. Record Pod ID, template, GPU, data center, network volume, session, timestamps, and estimated hourly cost. A user-selected Pod must belong to the same workspace and data center and expose the private worker port; cross-account and unverified Pods are rejected.

The cloud-settings UI lists eligible existing Pods with name, GPU, data center, template, runtime, volume ID, and health state. `Use selected Pod` binds it to the current cloud session; `Create new Pod` uses the managed template and reconnects it to the persistent volume. The controller treats the 20-minute template cleanup as an external lifecycle event and reconciles the selected Pod through the RunPod API before every dispatch.

## 5. Implement Pod readiness

The entrypoint:

1. Validates configuration and secret references.
2. Confirms `/workspace` is the expected network volume.
3. Checks capacity and job-specific writability.
4. Verifies model and workflow hashes.
5. Starts ComfyUI on loopback/private interface.
6. Checks `/system_stats` and required model enumeration.
7. Validates the API graphs without queuing generation.
8. Starts the authenticated worker gateway.
9. Marks the session ready only after all checks pass.

Run a real image/video smoke generation for a new release or operator-requested qualification. Do not run paid smoke generation on every ordinary restart.

## 6. Implement the ComfyUI worker

Execution sequence:

1. Acquire a leased job and verify its idempotency/state.
2. Create unique per-job input/output directories.
3. Download approved references from object storage and verify hashes.
4. Patch a copy of the approved API workflow.
5. Submit `POST /prompt` and persist the returned `prompt_id` before reporting progress.
6. Consume `/ws` events and heartbeat the lease.
7. Reconcile via `/history/{prompt_id}` after reconnect or worker restart.
8. Collect declared outputs and run full decode/FFprobe validation.
9. Generate proxies, thumbnails, waveform, and technical metadata.
10. Upload to temporary object-storage keys and verify checksums.
11. Commit artifact/lineage/cost records in one transaction, then mark success.
12. Release capacity and clean scratch according to retention policy.

Start with one active H3 graph per Pod. Increase concurrency only after measured memory, latency, and output-quality tests.

Cancellation updates the job, calls `/interrupt` when running, uploads any required logs, and executes cleanup in a guaranteed finally path.

## 7. Implement durable recovery and cost control

- Store request, attempt, Pod ID, ComfyUI prompt ID, lease owner, heartbeat, input hashes, output hashes, and error class.
- On lease expiry, query ComfyUI before resubmitting to prevent duplicate generation.
- Retry only transient capacity/network/rate-limit failures with capped exponential backoff and jitter.
- Rights, license, validation, quota, moderation, and checksum failures require intervention.
- Reserve estimated cost at submission and reconcile actual GPU/provider/storage cost at terminal state.
- Enforce per-job attempts, per-project budget, idle timeout, and maximum cloud-session duration.
- Switching local stops dispatch, drains by default, confirms artifact commits, and terminates the Pod.
- Termination preserves the network volume. Never delete the volume through normal teardown.

## 8. Operational API and UI

```text
POST /v1/projects/{id}/cloud-session
GET  /v1/cloud-sessions/{id}
POST /v1/cloud-sessions/{id}:bind-pod
GET  /v1/runpods?eligible=1
POST /v1/runpods/{id}:select
POST /v1/lora-imports
GET  /v1/lora-imports
GET  /v1/lora-imports/{id}
POST /v1/cloud-sessions/{id}:drain
POST /v1/cloud-sessions/{id}:cancel
GET  /v1/jobs/{id}
POST /v1/jobs/{id}:cancel
GET  /v1/jobs/{id}/events
GET  /v1/workflow-releases
POST /v1/workflow-releases/{id}:qualify
```

Show mode, Pod state, queue position, active node/progress, elapsed time, estimated/actual cost, retry reason, and safe logs. Cloud controls require confirmation and display active job count before teardown.

## Acceptance gate

- [ ] Every local-mode UI/API/worker path produces zero RunPod create/start calls.
- [ ] Explicit cloud mode creates one Pod from template `bii5d425kp` against the persistent volume, or binds the Pod selected in settings.
- [ ] A Pod removed by the template's 20-minute inactivity cleanup is detected before dispatch and recreated against the same volume.
- [ ] A user-selected LoRA URL imports directly to the network volume, records license and provenance, and remains draft until pilot approval.
- [ ] Pod readiness fails on a missing or altered model file without downloading a replacement.
- [ ] H3 Image produces a valid image from the approved graph.
- [ ] Ref2VA produces an MP4 with expected dimensions, 24 FPS video, valid frame count, and stereo audio.
- [ ] FL2VA honors the approved first/last-frame workflow when enabled.
- [ ] A browser reconnect and worker restart reconcile the same ComfyUI prompt without a duplicate job.
- [ ] Pod loss, cancellation, full disk, OOM, and partial upload tests reach safe terminal/retry states.
- [ ] Every output has prompt, workflow, model hashes, references, parameters, seed where supported, and checksum.
- [ ] Switching local drains uploads, terminates compute, and leaves the volume available for the next session.
