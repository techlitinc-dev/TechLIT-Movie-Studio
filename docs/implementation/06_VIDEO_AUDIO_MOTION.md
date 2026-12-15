# Phase 06 — Video, audio, and motion

## Objective

Build Create Video, Edit Video, Motion Control, Dialogue/Voice, Localization, and the media inspector using H3 Ref2VA, H3 FL2VA, OpenAI-compatible language endpoints, and deterministic media tooling.

## Dependencies

- Phases 00–05.
- Qualified Ref2VA workflow and optional FL2VA workflow.
- Approved character/location/prop/voice Elements.
- Video prompt and acting compilers.
- FFmpeg/FFprobe workers and waveform/proxy generation.

## Deliverables

- Video Studio control rail, history, and player.
- Reference-driven generation with native synchronized stereo audio.
- Exact first/last-frame generation.
- Motion-reference workflow and controlled multi-shot settings.
- Dialogue/voice-reference and localization workspace.
- Video edit actions mapped only to approved routes.
- Result inspector with recreate, reference, review, and download.

## 1. Build Create Video

Follow screenshots `17`, `20`–`23`.

### Left control rail

- Tabs: Create Video, Edit Video, Motion Control.
- Preset card with Change action and visual preset drawer.
- Optional Start frame and End frame slots.
- Multi-shot toggle with explanation and shot-count/cut editor when enabled.
- Auto-growing prompt with inline Elements.
- Enhancement toggle, native sound toggle, and reference tray.
- Approved route, duration, output profile, candidate count, and cost estimate.
- Generate button with budget and cloud-mode status.

### Right output pane

- History and How it works tabs.
- Search/filter, grid/list, and zoom controls.
- Empty state with Upload, paste, and approved example shots.
- Processing cards with Cancel, current stage, elapsed time, and cloud state.
- Completed player with play/pause, mute, scrubber, speed, fullscreen, captions, and comments.

Presets are versioned CINEDANCE-style direction packages containing framing, FOV, operator behavior, physics, lighting, and pacing. They select no external model.

## 2. Implement route selection

| User intent | Route | Required input |
|---|---|---|
| Preserve approved identities/locations/props while composing a new shot | `minimax_h3_ref2va` | At least one reference and a sealed shot prompt |
| Copy motion/camera behavior from a reference clip | `minimax_h3_ref2va` | Motion/camera video plus subject references |
| Generate dialogue/ambience synchronized to a shot | `minimax_h3_ref2va` | Shot references, exact dialogue, and optional authorized voice/audio |
| Animate an exact opening frame | `minimax_h3_fl2va` | One approved first-frame image |
| Control both opening and ending composition | `minimax_h3_fl2va` | Approved first and last frames |

Auto-route only from explicit intent and show the reason. The user can change route before submission. Never send Ref2VA requests to FL2VA weights or vice versa.

For Ref2VA, display reference order and connection tags such as `<Picture 1>`, `<Video 1>`, and `<Audio 1>`. Enforce the active workflow's reference limits; the documented baseline accepts up to 9 images, 3 videos, and 3 audio clips.

## 3. Implement keyframe and multi-shot controls

Frame picker tabs: Uploads, Image Generations, Elements, and Favorites. Show dimensions, crop, rights, and source shot. Start/end images must share output aspect and approved continuity state.

FL2VA uses exact keyframe intent. Ref2VA uses images as references and must not claim pixel-exact first/last-frame behavior.

Multi-shot editor:

- Default is single continuous take.
- Each internal shot has duration, first frame, active Elements, blocking, FOV, camera, action, lighting, and audio.
- Explicit cut types and continuity checks preserve screen direction, geography, props, damage, and emotional progression.
- Validate the total against H3's 24 FPS and `17k + 5` frame grid and 4–15 second baseline.
- Native 16:9 output is 1344×768 unless another qualified H3 profile is selected.

Draft-first mode limits candidate count and uses the approved draft workflow where available. Final mode uses the qualified baseline. Record any optional H3 Turbo LoRA as a separate workflow release and quality choice.

## 4. Build Motion Control

Follow `19_motion_control_tab.jpg` with two primary slots:

1. **Motion/camera reference** — video with duration and decoded-stream validation.
2. **Subject/character** — approved image or Element with visible identity/body anchors.

Add optional location, prop, style, and voice references only if the active Ref2VA workflow has capacity. Assign the video reference an explicit `motion` or `camera` role; do not let it override identity or geography unintentionally.

The compiled prompt states which reference controls each property and describes the desired current action states. Preview the ordered manifest before submission. Output remains a Ref2VA generation with full lineage.

## 5. Build Dialogue, Voice Reference, and Localization

Follow the visual structure of `24`–`26`, with the approved H3 audio-video route.

### Dialogue

- Exact script textarea with character/Element tokens.
- Fixed voice prompt inserted verbatim for speaking characters.
- Authorized voice/audio references and a 500-character voice-details summary.
- Scene context and acting beat map.
- Advanced direction for pace, pause, volume, accent behavior, ambience, and silence tails.
- Ref2VA generates the shot and synchronized audio; the UI does not advertise a standalone TTS model.

### Voice Reference

- Upload or record authorized voice media.
- Store performer, consent, permitted project/territory, expiry, and revocation state.
- Create a voice Element linked to the character.
- Generate a short Ref2VA dialogue test and extract a WAV editorial derivative with FFmpeg.
- Display waveform, transcript, duration, sample rate, channels, and review decision.

### Localization

- OpenAI-compatible language endpoint translates approved dialogue with a structured glossary and character voice constraints.
- Human approves the translated script.
- Ref2VA regenerates the shot using authorized voice references and translated dialogue.
- Review lip motion, meaning, timing, and cultural context before publishing.
- Store language, source script revision, translation revision, and output lineage.

## 6. Map Edit Video actions to approved implementations

| UI action | Implementation |
|---|---|
| Edit video / Change scene / Relight | Ref2VA with original video, active Element references, and one narrow change/preserve brief |
| Extend | FL2VA using the approved last frame as the next opening frame, or Ref2VA when reference-guided continuation is explicitly selected |
| Trim | FFmpeg stream/copy or re-encode at frame-accurate boundaries |
| Reframe | FFmpeg crop/scale/pad with preview and safe-area guides |
| Upscale | Deterministic FFmpeg high-quality scaling; output labeled post-processed |
| Remove Background | User-supplied or manually edited matte with FFmpeg alpha compositing; no automatic AI background-removal claim |
| SDR/HDR conversion | Validated FFmpeg color-transform/tonemap presets with colorist review |
| Edit Color Palette | Deterministic color adjustment for global changes; Ref2VA for content-aware relighting/restyling |
| Extract audio | FFmpeg WAV/Stems derivative where source streams permit |

Every edit opens a settings panel with source, output, estimated cost, and lineage. Processing creates a new AssetVersion and leaves the source intact.

## 7. Build the result inspector

Follow `43`–`45`:

- Large playback canvas with Edit, Extend, and Trim quick actions.
- Playback bar with timecode, speed, mute, status, comments, and fullscreen.
- Info tab with highlighted Element tokens, Copy prompt, route, workflow, references, duration, aspect, dimensions, sound, seed, cost, and provenance.
- Edit tab with the mapped actions above.
- Comments tab with timecoded annotations and review status.
- Recreate, Reference, Download, Favorite, Share, Create/Assign Element, Send to Canvas, and Delete.

Recreate opens a new draft from the exact manifest. Reference attaches the selected video with an explicit role. Download offers original, proxy, audio, captions, and provenance manifest based on permission.

## 8. Review and media QC

Automatically validate:

- Container, codec, dimensions, FPS, duration, frame count, and full decode.
- Audio codec, sample rate, stereo channels, silence, clipping, and loudness.
- Black/frozen frames, incomplete upload, and checksum.
- Reference manifest and approved workflow/model hashes.

Creative review covers identity, first frame, blocking, gaze, optics, motion/physics, acting, exact dialogue, voice, continuity, and edit handles. Automated signals assist but do not approve a shot.

## Acceptance gate

- [ ] Video Studio exposes only Ref2VA and FL2VA routes with correct capabilities.
- [ ] Ref2VA reference order and roles are visible before generation and preserved in the manifest.
- [ ] Motion Control combines a motion video and subject through Ref2VA.
- [ ] FL2VA first/last-frame jobs cannot be dispatched to Ref2VA weights.
- [ ] Dialogue uses exact script and fixed voice identity; voice references require authorization.
- [ ] Localization requires translated-script approval before Ref2VA generation.
- [ ] Trim, reframe, scale, matte compositing, color conversion, and extraction run as deterministic editorial jobs.
- [ ] Player and inspector support comments, recreate, reference, download, and complete provenance.
- [ ] An accepted shot passes technical QC and human creative review before entering the locked timeline.
