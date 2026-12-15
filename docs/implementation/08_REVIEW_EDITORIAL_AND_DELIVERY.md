# Phase 08 — Review, editorial, and delivery

## Objective

Turn generated candidates into an approved film through structured review, continuity tracking, non-destructive editorial, deterministic finishing, and reproducible delivery packages.

## Dependencies

- Phases 00–07.
- Approved image/video assets and complete provenance.
- FFmpeg/FFprobe, OpenTimelineIO, and caption/transcript tooling.
- Versioned object storage and project change control.

## Deliverables

- Unified review inbox and timecoded comments.
- Sequence continuity and acceptance gates.
- Multi-track timeline with non-destructive source references.
- Trim, reframe, scale, color, matte, audio, and caption workflows.
- Master/proxy/audio/timeline/provenance exports.
- Enhanced asset classification and final archive.

## 1. Build the review inbox

Provide queues for:

- New assets awaiting technical QC.
- Candidates awaiting creative review.
- Continuity conflicts.
- Rights/approval blockers.
- Stale outputs caused by locked-record changes.
- Delivery QC failures.

Review filters include project, sequence, scene, shot, character, provider, workflow, status, and reviewer. Side-by-side comparison supports synced playback, frame stepping, zoom, difference view, and A/B audio.

A review decision includes:

```text
asset version
decision: approved | rejected | changes_requested
checklist results
timecoded comments
continuity effects
reviewer and timestamp
source prompt/workflow/model revisions
```

Approval is role-restricted. A favorite or high automated score does not count as approval.

## 2. Implement technical and creative QC

### Automated checks

- File hash, media type, full decode, container, codecs, dimensions, FPS, duration, and frame count.
- Audio channels, sample rate, clipping, silence, loudness, and sync discontinuities.
- Black/frozen frames, empty frames, thumbnails, proxy integrity, and caption timing.
- Manifest completeness, model/workflow allowlist, reference hashes, rights status, and source revisions.
- Optional OCR/flicker/similarity signals routed to reviewers as warnings.

### Creative checklist

- Required subjects in frame one and correct first/last keyframes where requested.
- Identity, wardrobe, props, handedness, damage, weather, and accumulated state.
- Geography, screen direction, body orientation, gaze, and camera side.
- FOV, composition, camera operator behavior, and focus.
- Motion, mass, contact, cloth/hair, fluid, and particles.
- Lighting direction, exposure, palette, and period rules.
- Acting objective, beats, tactics, listening, eye life, and state continuity.
- Exact dialogue, voice identity, ambience, silence handles, and edit hook.

Store failures by shot-card section so a prompt repair can patch only the failed area.

## 3. Maintain sequence continuity

The continuity board has one row per character per scene and columns for wardrobe, wounds, dirt, wetness, hair/makeup, physical state, and held props. Location/prop boards track time, weather, damage, arrangement, and state.

When a take is approved:

1. Propose the outgoing state from the shot card and reviewer updates.
2. Require confirmation of any change.
3. Write a new ContinuityRecord linked to the accepted AssetVersion.
4. Update subsequent shot-card asset-state recommendations.
5. Flag conflicts rather than silently resetting state.

A sequence cannot enter picture lock with unresolved continuity blockers.

## 4. Build the non-destructive timeline

Use a typed timeline document rather than modifying source files:

```text
TimelineRevision
  └── Track (video, dialogue, effects, music, captions)
      └── Clip (asset version, source in/out, timeline in/out, speed, effects)
```

Features:

- Multiple video/audio/caption tracks.
- Ripple/roll/trim, split, slip/slide, snapping, markers, and transitions.
- Source monitor and timeline monitor.
- Timecode, zoom, magnetic selection, keyboard editing, and undo/redo.
- Proxy playback with original-master conform.
- Track mute/solo, volume, fades, pan, and loudness meters.
- Comment markers and review approval status per clip.
- Autosave with immutable named revisions.

Only accepted takes enter the locked picture track by default. A reviewer can explicitly add a draft to a separate assembly track.

## 5. Implement deterministic finishing

All finishing operations create new derived AssetVersions with source lineage.

| Operation | Implementation requirements |
|---|---|
| Trim/extend handles | Frame-accurate source ranges; generative extension remains an H3 job from Phase 06 |
| Reframe | Crop/scale/pad with aspect presets, custom safe areas, and per-shot keyframes where supported |
| Upscale | Deterministic high-quality FFmpeg scaling; record algorithm and output dimensions |
| Color | Versioned lift/gamma/gain, exposure, saturation, and validated color-space transforms |
| SDR/HDR | Explicit input/output color metadata and validated tonemap presets |
| Matte composite | User-supplied/manual alpha matte, FFmpeg merge/overlay, and edge review |
| Audio | Resample, channel map, denoise only through approved deterministic filters, fades, mix, and loudness normalization |
| Captions | SRT/VTT import/export, timing editor, speaker labels, and safe-area preview |

Show before/after preview and output settings before starting. Do not present deterministic scaling as a generative super-resolution model.

## 6. Implement audio finishing

- Extract dialogue/audio from accepted Ref2VA clips to WAV derivatives.
- Align approved alternate dialogue/localization versions.
- Edit silence tails and dialogue seams.
- Add only rights-cleared music and effects uploads.
- Mix dialogue, effects, ambience, and music on separate tracks.
- Generate loudness/true-peak reports and stereo masters/stems.
- Preserve original generated audio and all source references.

A voice change or translated performance remains an approved Ref2VA regeneration workflow, not a hidden audio-model call.

## 7. Build export and delivery

Export presets define container, codec, dimensions, FPS, color, audio, captions, and target. Include:

- Mezzanine picture master.
- H.264/H.265 viewing copy.
- Original generated sources used in the timeline.
- Stereo mix and dialogue/effects/music stems where available.
- SRT/VTT captions and timecoded transcript.
- OpenTimelineIO plus EDL/FCPXML interchange as required.
- Poster frames and approved trailers.
- Checksums, QC report, rights summary, and `manifest.json`.

The delivery manifest links:

```text
Project Constitution + Story/Script revisions
Sequences + scenes + shots + shot-card revisions
Element and Asset versions
Knowledge packs + prompt/audit versions
Providers + models + model-file hashes + workflow releases
Generation and post-process jobs
Continuity and review decisions
Timeline revision + export settings
Rights records + final file checksums
```

Export uses temporary keys, verifies every file, commits the Delivery record atomically, and emits a completion event. A failed export leaves prior deliveries intact.

## 8. Archive and restore

- Export the numbered project tree from Phase 02.
- Include rejected versions according to retention policy and review lessons.
- Store database snapshot/export, media manifests, and independent object-storage copies.
- Perform a restore test into a new workspace with an ID map.
- Verify timeline references, rights records, provenance, and final checksums after restore.

## Acceptance gate

- [ ] Reviewers can compare candidates, add timecoded comments, and approve/reject with a complete audit record.
- [ ] Accepting a take updates outgoing continuity and identifies downstream conflicts.
- [ ] Timeline edits never mutate source assets and survive refresh/reconnect.
- [ ] Every finishing operation has source lineage and a before/after review.
- [ ] Picture lock is blocked by unresolved rights, stale dependencies, or continuity blockers.
- [ ] A short pilot timeline exports picture, audio, captions, timeline interchange, QC, and complete provenance.
- [ ] Export interruption does not corrupt an existing delivery or produce a committed partial master.
- [ ] Archive restore reconstructs the project, timeline, references, and checksums in a clean environment.
