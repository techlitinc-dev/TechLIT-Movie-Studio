# Phase 05 — Image Studio and pre-production

## Objective

Build the image-generation workspace, reference/Element composition, Cast Builder, Location Builder, surgical editing, and image inspector using only H3 Image and GPT Image.

## Dependencies

- Phases 00–04.
- Qualified H3 Image ComfyUI workflows and/or MiniMax Images API.
- Configured OpenAI Images API and approved GPT Image model identifier.
- Image prompt compiler from Phase 03.

## Deliverables

- Image Studio with history grid and floating composer.
- Upload/reference/Element pickers and ordered reference tray.
- Capability-driven controls and live cost estimate.
- Eight-step Cast Builder producing three-panel character sheets.
- Location Builder with color-transfer and camera controls.
- Text-to-image, multi-reference composition, and surgical edit flows.
- Image detail inspector and cross-modal actions.

## 1. Build the Image Studio layout

Follow screenshots `09`–`16`:

- Header and filter/view controls.
- Date-grouped image history with responsive grid/masonry presentation.
- Hover/focus actions for Open, Recreate, Reference, Favorite, Download, and context menu.
- Floating bottom composer with auto-growing prompt and attached-reference strip.
- Controls for upload, Elements, route, aspect ratio, quality, dimensions/area, and candidate count.
- Generate button with live estimated cost and budget state.
- Optimistic processing cards with Cancel and progress.

Keep original aspect ratios in the feed and avoid layout shifts when thumbnails load. The composer remains visible above the safe-area inset.

## 2. Implement the reference and Element pickers

Reference dialog tabs:

- Uploads.
- Elements.
- Generations.
- Liked.

Include Recent/All, search, sort, type/rights filters, upload dropzone, and selected count. Clicking a tile toggles a high-contrast selected outline and checkmark. Show `Added to prompt` as a non-blocking announcement.

The Element picker displays category icon, thumbnail, name, handle, version, state, rights, and approval. Selecting an Element:

1. Inserts an inline `@handle` token at the caret.
2. Binds the exact approved ElementVersion.
3. Adds its selected media to the ordered reference tray.
4. Records the reference role: identity, wardrobe, location, prop, style, color, or other supported role.

Removing a token or tray item requires consistent behavior: ask whether to remove all associated references or retain an explicitly detached reference. Never leave an invisible binding.

## 3. Implement the approved model picker

The picker contains only:

| Internal route | Display label | Available through |
|---|---|---|
| `minimax_h3_image` | MiniMax H3 Image | ComfyUI or MiniMax Images API |
| `gpt_image` | GPT Image | OpenAI Images API |

Each option shows a concise capability summary based on the active adapter. Search is unnecessary with two entries, but the same component can retain keyboard navigation and disabled reasons.

The capability schema controls visible fields:

- H3 Image: text-to-image/edit, ordered references, structured dimensions or area/aspect ratio, output format, candidate count, and adapter-supported prompt enhancement.
- GPT Image: generation/edit, configured size, quality, format, compression, background/mask/markup only when the selected deployment supports them.
- Do not show a negative-prompt field for the H3 Image distilled workflow.
- Do not assume an OpenAI-compatible story endpoint implements image generation.

## 4. Implement request compilation and live estimates

On every relevant control change:

1. Revalidate active Element versions and rights.
2. Compile a prompt preview without calling the model.
3. Validate reference count, media limits, size, aspect, and batch.
4. Estimate hosted API cost or GPU time using the active provider/workflow.
5. Multiply by candidate count and display the total.
6. Reserve budget at submission using an idempotency key.

For hosted H3 Image:

- Use `POST /v1/images/generations` and `/v1/images/edits` under the configured MiniMax base URL.
- Support one to sixteen references when the selected endpoint allows them.
- Inspect every `data[]` item for partial failures.
- Persist `revised_prompt` when prompt enhancement is active.
- Download URL results promptly, checksum them, and store them in artifact storage.

For GPT Image:

- Use the official Images API generation/edit endpoints.
- Decode base64 output and verify the decoded media before commit.
- Record model, size, quality, format, usage, request ID, and safety identifier according to privacy policy.
- Retry transient failures only; moderation and input errors require review.

## 5. Build the Cast Builder

Follow `31_cinema_build_your_cast_modal.jpg` and `32_cinema_ai_cast_results.jpg`, renamed **Cast Builder** and powered by H3 Image.

### Eight steps

1. **Genre** — visual cards for the project's approved genre choices.
2. **Budget in millions** — production-scale guidance for costume/detail complexity; not a generation charge.
3. **Era** — year/period and technology constraints inherited from the Constitution.
4. **Archetype** — narrative role and manner, without stereotyping protected traits.
5. **Identity** — authorized descriptive identity anchors; no real-person name shortcut.
6. **Physical Appearance** — age, build, posture, hair, facial hair, marks, and eye-life anchors.
7. **Details** — triggered tics, mask/crack, movement, voice summary, and state requirements.
8. **Outfit** — wardrobe, materials, wear, and separate signature props.

Provide Back, Next, step navigation, completion markers, and a constrained Randomize action. Randomize fills only unlocked fields and must preserve rights, era, and locked project choices.

On review:

- LLM prompt agent converts the wizard into the image task and character-profile draft.
- H3 Image generates front full-body, back full-body, and large three-quarter portrait in a consistent three-panel sheet.
- Keep panel layout and identity anchors consistent; use a neutral background and qualified project lighting template.
- Candidate count controls sheets, not panels.
- The output inspector allows Create Element with the sheet attached.
- Creating the character also creates drafts for master acting profile, fixed voice prompt, state list, and rights checklist.

A character becomes generation-eligible only after identity review, rights approval, and ElementVersion approval.

## 6. Build the Location Builder

Follow `36_cinema_cinematic_locations_bar.jpg`:

- Prompt placeholder `Describe your location`.
- H3 Image route and structured area/dimensions.
- Candidate stepper within workflow/budget limits.
- Color-transfer picker selects an approved image and extracts or accepts a 60/30/10 palette.
- Camera dialog controls shot type, height, angle, direction, lens/FOV intent, movement only for later video, and aperture/focus intent.
- Location geography fields describe foreground, midground, background, landmarks, entrances, and light direction.

Color transfer uses the reference as palette guidance while retaining the new location's geometry. Store the reference role and derived palette in the manifest. On approval, offer variants for dawn/day/night, weather, and story damage as new ElementVersions.

## 7. Implement surgical image edits

Approved edit order:

1. H3 Image for normal multi-reference generation, composition, and edits.
2. GPT Image for complementary typography, product/context work, masks, or narrow local edits supported by the active deployment.

Use the original immutable AssetVersion and one narrow change:

```text
Edit the image: [goal].
CHANGE: [one precise change and any required fill].
PRESERVE EXACTLY: [identity, geometry, camera, wardrobe, props, light, shadows, grade, and all unnamed content].
ONLY CHANGE: [restatement].
```

The UI displays parent/child comparison, drift warnings, and Save as New Version. Rebuilding a composition is labeled Regenerate, not Edit. Every edit creates a child AssetVersion and preserves the parent.

## 8. Build the image detail inspector

Follow `16_image_detail_dialog.jpg`:

- Large preview with zoom, pan, fullscreen, and comments.
- Right inspector with Info, Edit, and Comments.
- Prompt card with references, full prompt, revised prompt if present, and Copy.
- Details for route, workflow, dimensions, quality, seed where supported, creator, cost, rights, and hashes.
- Primary `Turn to video` action.
- Recreate, Reference, Download, Favorite, Share, Create Element, Assign to Element, Send to Canvas, and Delete.

`Recreate` loads the exact source revisions and parameters into a new draft. If a source has become stale, show the differences and require confirmation. `Turn to video` chooses Ref2VA for reference-driven composition or FL2VA when the user requires an exact first frame.

## 9. API and events

```text
POST /v1/images:compile
POST /v1/images:estimate
POST /v1/generations
POST /v1/assets/{id}:edit-image
POST /v1/assets/{id}:recreate
POST /v1/assets/{id}:turn-to-video
POST /v1/cast-builders:compile
POST /v1/location-builders:compile
```

Emit prompt compiled, estimate created, job queued, progress, artifact committed, review requested, and Element created events. Browser progress uses the shared job channel and reconciles from the API after reconnect.

## Acceptance gate

- [ ] Image composer matches the reference hierarchy and works with keyboard-only input.
- [ ] Only H3 Image and GPT Image appear in the picker or provider discovery response.
- [ ] Inline Elements and the visible reference tray always resolve to the same immutable versions.
- [ ] Candidate count updates estimate and reservation correctly.
- [ ] Cast Builder completes eight steps and produces a reviewable H3 Image three-panel sheet.
- [ ] Location Builder records color reference, palette, geography, and camera controls.
- [ ] Hosted H3 partial failures and GPT Image errors produce accurate per-candidate states.
- [ ] Surgical edits preserve parent lineage and open a comparison review.
- [ ] Turn to video carries the exact AssetVersion and selects the appropriate H3 route.
- [ ] An approved image can become an Element and be used in a later shot without copying or losing provenance.
