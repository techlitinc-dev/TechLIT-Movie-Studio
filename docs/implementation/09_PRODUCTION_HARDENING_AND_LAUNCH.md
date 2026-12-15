# Phase 09 — Production hardening and launch

## Objective

Qualify the complete application for production use through security, reliability, performance, cost governance, model regression, recovery, and an operational launch process.

## Dependencies

- Phases 00–08 accepted.
- Production infrastructure, managed secrets, backups, monitoring, and alerting.
- Approved H3/H3 Image licenses and provider terms.
- A real pilot scene and measured reference workloads.

## Deliverables

- Production security and privacy controls.
- Load, failure, browser, accessibility, and model regression suites.
- SLOs, dashboards, alerts, and cost/usage administration.
- Backup, disaster recovery, rollback, and incident runbooks.
- Workspace plans/budgets and safe publishing controls.
- Final launch and operational acceptance report.

## 1. Complete security and rights hardening

- SSO/MFA for operators and workspace administrators.
- Project-scoped RBAC for director, editor, prompt operator, cloud operator, reviewer, and administrator.
- Least-privilege service identities and short-lived credentials where supported.
- TLS everywhere, private ComfyUI/inference ports, authenticated worker gateway, and signed media URLs.
- Server-side provider allowlist and policy checks on every request, retry, rerun, and Canvas node.
- SSRF protection with URL allowlists, redirect limits, network-egress rules, byte/pixel/duration limits, and timeouts.
- Upload malware/media validation, custom-node source review, pinned dependencies, container scanning, and signed images.
- Secret redaction in logs, traces, audits, browser errors, workflow JSON, and exported manifests.
- Rights/consent gates for real-person likeness and voice, including territory, scope, expiry, and revocation.
- Public-share authorization, expiring links, derivative-only publishing, and revocation tests.
- Immutable audit events for rights, model release, prompt, cloud, export, publish, and deletion actions.

Conduct threat modeling for project isolation, malicious media, prompt injection, Canvas graph abuse, provider callbacks, object-storage keys, and RunPod lifecycle operations.

## 2. Enforce the approved model boundary in CI

Add a registry test and source-policy check covering:

- Allowed image IDs: `minimax_h3_image`, `gpt_image`.
- Allowed video/audio generation IDs: `minimax_h3_ref2va`, `minimax_h3_fl2va`.
- OpenAI-compatible text profiles remain separate from media generation.
- FFmpeg/FFprobe operations are typed post-processors, not generative providers.
- No route, capability, Canvas node, database seed, UI option, or provider adapter can expose another model.
- A direct API request with an unknown model receives a stable rejection even when the UI is bypassed.

Run contract tests against the configured OpenAI-compatible text endpoint, OpenAI Images API, MiniMax Images API, RunPod API, and ComfyUI using recorded sanitized fixtures plus scheduled live smoke tests.

## 3. Build reliability and failure coverage

Test at minimum:

- Duplicate Generate clicks and repeated idempotency keys.
- Browser disconnect, WebSocket loss, and stale UI reconciliation.
- Worker restart, lease expiry, and duplicate job-consumer delivery.
- RunPod capacity failure, zero-GPU restart, provisioning timeout, and Pod loss.
- ComfyUI validation error, stalled node, OOM, corrupt output, and missing history.
- Hosted provider timeout, rate limit, partial image success, moderation block, and malformed response.
- Full network volume, object-storage outage, multipart interruption, and checksum mismatch.
- Locked-script change during queued production and revoked rights before publish.
- Cloud drain with active jobs and local switch during upload.

Verify at-least-once execution with idempotent commits and provider reconciliation before paid retry. Unknown outcomes enter reviewable recovery rather than automatic repeated generation.

## 4. Run performance and capacity qualification

Measure with pinned prompts, references, seeds, steps, output shapes, and workflow releases:

- Control-plane API latency and concurrent project feeds.
- Upload/proxy throughput and timeline playback.
- LLM latency, token use, schema-repair rate, and cost.
- Pod provisioning, model verification, cold start, and warm start.
- H3 Image and Ref2VA/FL2VA peak VRAM, latency, failure rate, and candidate acceptance.
- Multiple-Pod scheduling and shared-volume read/write isolation.
- Export duration, storage growth, and cost per accepted second.

Start with one H3 graph per Pod and scale only from measurements. Establish per-GPU/workflow concurrency limits and queue backpressure. Keep benchmark results attached to the workflow release.

## 5. Implement observability and SLOs

Use one trace ID across browser request, knowledge pack, LLM call, prompt, cost reservation, cloud session, Pod, ComfyUI prompt, upload, review, timeline, and export.

Dashboards:

- API availability, latency, errors, and saturation.
- Queue depth, wait time, active leases, retries, and orphan recovery.
- Cloud sessions, provisioning time, idle time, GPU seconds, and termination state.
- Provider errors, token/media usage, and cost.
- Candidate acceptance, continuity failures, prompt-audit failures, and model-release quality.
- Storage use, backup success, restore age, and delivery QC.

Initial objectives to calibrate from pilot measurements:

- 99.9% control-plane API availability.
- 100% accepted artifacts with complete provenance.
- 100% RunPod create/start calls linked to an authorized cloud session.
- 100% committed jobs reconciled to a terminal state.
- Alerts for idle cloud spend, budget burn, repeated retries, stalled jobs, failed backups, and SLO burn.

## 6. Implement usage, plans, and budget administration

Adapt the profile/credit presentation from `01`–`02`, `08`, and `48` to real studio accounting:

- Workspace plan and seat count if commercial billing is enabled.
- Included internal credits only if a defined ledger exchange rate exists.
- Separate actual currency, GPU seconds, hosted API charges, and storage.
- Monthly/annual plan display uses current billing data, never copied source prices or model promotions.
- Per-project hard/soft budgets and per-user cloud permissions.
- Cost reservation before generation and actual reconciliation afterward.
- Usage export by workspace, project, sequence, shot, user, provider, and workflow.

The Generate button displays the current estimate and remaining-budget impact. Estimated credits cannot substitute for actual currency accounting.

## 7. Backup, recovery, and rollback

### Backup

- PostgreSQL point-in-time recovery and scheduled snapshots.
- Versioned object storage with independent backup copies.
- Network-volume model/workflow manifests and checksum inventory.
- RunPod template, image digest, infrastructure configuration, and provider-policy export.
- Rejected-version and review archive according to retention policy.

### Recovery

1. Restore control-plane services and secrets references.
2. Restore PostgreSQL and object-storage lineage.
3. Create a replacement Pod from the pinned template in cloud mode.
4. Attach the same or verified migrated volume.
5. Verify model/workflow hashes.
6. Reconcile provider and ComfyUI job IDs before retry.
7. Restore a sample project, timeline, and delivery and verify checksums.

### Rollback

Keep previous web/API/worker images, database migration policy, RunPod image, ComfyUI release, workflow releases, prompt compilers, and provider schemas. Model/workflow rollback uses a previously qualified release rather than editing the failed release in place.

## 8. Run the final pilot and launch rehearsal

Use one representative scene to rehearse:

1. Foundation, rights, brief, Bibles, and locked script.
2. Breakdown, missing assets, shot cards, and continuity.
3. Cast Builder and Location Builder with H3 Image.
4. GPT Image complementary generation/edit where required.
5. Local Ref2VA submission and proof that no Pod starts.
6. Explicit cloud switch, pinned Pod startup, and model verification.
7. Ref2VA native audio/video and FL2VA keyframe shot if required.
8. Motion reference, dialogue, voice authorization, and localization review.
9. Cinema composer, Element binding, Canvas execution, and prompt patching.
10. Review, continuity update, timeline, finishing, captions, and delivery.
11. Cloud drain, artifact commit verification, Pod termination, and volume persistence.
12. Backup restore, incident drill, cost reconciliation, and rollback rehearsal.

Record actual limits and prompt lessons. Promote only the workflow/model releases that pass the pilot.

## 9. Launch runbook

- Freeze qualified provider/model/workflow releases.
- Apply production migrations and verify rollback plan.
- Deploy web/API/worker with canary or blue/green strategy.
- Verify DNS, TLS, SSO, RBAC, storage, queues, and observability.
- Run synthetic local-mode and hosted-provider smoke tests.
- Run one operator-approved cloud smoke test if the release changed.
- Enable pilot workspaces first, monitor cost and errors, then expand gradually.
- Publish operational contacts, support scope, incident process, retention policy, and user guide.
- Keep automatic Pod creation disabled outside explicit project cloud sessions.

## Acceptance gate

- [ ] Security review and threat-model actions are closed or formally accepted by the owner.
- [ ] CI rejects every unapproved generative model route.
- [ ] All failure-injection tests reach safe states without duplicate committed paid work.
- [ ] Dashboards and alerts cover control plane, providers, cloud, jobs, cost, quality, and backups.
- [ ] A production-scale load test meets agreed capacity and queue objectives.
- [ ] Backup restore and application/workflow rollback rehearsals pass.
- [ ] The full pilot scene passes creative, technical, rights, cost, and provenance review.
- [ ] Local mode produces zero Pod create/start calls across the complete regression suite.
- [ ] Cloud teardown terminates compute only after committed outputs are verified.
- [ ] Launch approval records qualified releases, known limitations, SLOs, and operational ownership.
