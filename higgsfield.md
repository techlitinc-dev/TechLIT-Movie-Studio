# Higgsfield AI — Complete Feature Breakdown & Reverse-Engineering Study

> **Source Material:** Full UI, dialog, and workflow analysis of [Master Higgsfield AI in 20 Minutes (Beginner Tutorial)](https://www.youtube.com/watch?v=3W1VhiKLNp4) by **Metics Media** (Duration: `20:47` / `1247s`), backed by 48 full-resolution `1920x1080` screenshots in [`screenshots/`](./screenshots/).

---

## Table of Contents

1. [Video Breakdown & Chapter Timeline](#1-video-breakdown--chapter-timeline)
2. [Platform Information Architecture & URL Routing](#2-platform-information-architecture--url-routing)
3. [Pricing, Plans & Credit Economy](#3-pricing-plans--credit-economy)
4. [Global Navigation, Explore Feed & Profile Menu](#4-global-navigation-explore-feed--profile-menu)
5. [Pillar 1 — Image Generation Studio (`/ai/image`)](#5-pillar-1--image-generation-studio-aiimage)
6. [Pillar 2 — Video Generation Studio (`/ai/video`)](#6-pillar-2--video-generation-studio-aivideo)
7. [Pillar 3 — Audio Generation Studio (`/audio`)](#7-pillar-3--audio-generation-studio-audio)
8. [Cinema Studio 4.0 (`/generate`) — End-to-End Director Workspace](#8-cinema-studio-40-generate--end-to-end-director-workspace)
9. [Global Assets Hub (`/asset/all`)](#9-global-assets-hub-assetall)
10. [Reverse-Engineered Architecture & Data Model (Study Blueprint)](#10-reverse-engineered-architecture--data-model-study-blueprint)
11. [Appendix: Supplementary Workspace Reference Notes (`ref/`)](#11-appendix-supplementary-workspace-reference-notes-ref)

---

## 1. Video Breakdown & Chapter Timeline

| # | Timestamp | Chapter | Core Capabilities Demonstrated | Key Screenshots |
|---|---|---|---|---|
| 1 | `00:00 – 01:18` | Intro | Three-pillar model (Image, Video, Audio) + Cinema Studio aggregator | — |
| 2 | `01:18 – 01:57` | Choosing Your Plan | Pricing tiers (Starter, Plus, Ultra, For Teams), Monthly vs Annual toggle, free generation & unlimited model perks | `01_pricing_monthly.jpg`, `02_pricing_annual_features.jpg` |
| 3 | `01:57 – 03:13` | Finding Your Way Around | `Explore` homepage, top navigation mega-menus (`Image`, `Video`, `Audio`), `Assets`, profile & credit counter | `03`–`08` |
| 4 | `03:13 – 07:03` | Generating Your First Image | `Create Image`, `+` References modal, `@` Elements, model picker (14+ models), aspect ratio, quality, resolution, batch size credit math, `Image Detail` modal | `09`–`16` |
| 5 | `07:03 – 10:01` | Generating Your First Video | `Create Video`, `Edit Video`, `Motion Control`, Preset/Model drawer, Start/End frame picker, `Enhance on`, Audio toggle, `Kling 3.0`, playback & download | `17`–`23` |
| 6 | `10:01 – 11:42` | Generating Your First Voiceover | `Text to Speech`, `Voice Change`, `Translate`, optional voice-clone upload, `Seed Audio 1.0`, `Voice details` prompt, `Advanced settings`, waveform player | `24`–`26` |
| 7 | `11:42 – 12:55` | Setting Up Your Cinema Studio Project | Cinema Studio dual-app shell, `New project` modal (`Test Ad`), project sidebar (`Project brief`, `Settings`, `Elements`, `Tools`) | `27`–`29` |
| 8 | `12:55 – 16:21` | Creating Your Elements | `AI Cast` + `CREATE YOUR SOUL CAST` wizard, 3-panel character turnaround sheets, `Cinematic Locations`, `New element` modal for Character, Location & Prop | `30`–`40` |
| 9 | `16:21 – 19:42` | Generating Your Cinema Studio Video | `Genre`/`Style`/`Camera` bars, `@mention` element autocomplete, `Cinema Studio 3.5` draft at `480p`, `Edit -> Upscale` (`ByteDance Upscale` to `1080p`), workspace switcher | `41`–`46` |
| 10 | `19:42 – 20:05` | Checking Your Assets and Credits | Global `Assets` hub (`/asset/all`), credit balance inspection (`30,059` -> `29,828` left) | `47`–`48` |
| 11 | `20:05 – 20:47` | Next Steps | Exporting generated images, videos, and TTS voiceover to an external NLE to assemble a finished commercial | — |

---

## 2. Platform Information Architecture & URL Routing

Higgsfield is structured as **two tightly coupled web shells** under `https://higgsfield.ai`:

1. **Main Higgsfield AI Shell** — Single-tool generators (`Image`, `Video`, `Audio`), `Explore` showcase, `API`/`MCP`, standalone studios (`Genjutsu`, `Katana`, `AI Influencer`, `Ads Studio`), `Pricing`, and `Assets`.
2. **Cinema Studio Shell (`/generate`)** — A project-scoped, stateful AI filmmaking IDE with its own left navigation rail, element registry (`@mentions`), `Canvas` node workflows, `Chat`, `AI Director`, and multi-modal Image/Video composer.

### Observed URL Routes

| Route | Purpose |
|---|---|
| `https://higgsfield.ai/` | `Explore` homepage & feature showcase |
| `https://higgsfield.ai/pricing` | Subscription plans (`Individual plans`, `Business plans`, `?type=team&period=annual`) |
| `https://higgsfield.ai/ai/image?model=<model_id>` | Image Generation Studio (e.g. `model=gpt_image_2`) |
| `https://higgsfield.ai/ai/video?model=<model_id>` | Video Generation Studio (e.g. `model=kling3_0`, `&select=preset&for=motion`) |
| `https://higgsfield.ai/ai/video/edit` | Video Editing Tools workspace |
| `https://higgsfield.ai/ai/video/motion?model=<model_id>` | Motion Control workspace (e.g. `model=kling-3-motion-control`) |
| `https://higgsfield.ai/audio` | Audio Studio (`Text to Speech`, `Voice Change`, `Translate`; sub-modes e.g. `?voiceMode=voiceover`, `?voiceMode=change-voice`, `?voiceMode=translate`) |
| `https://higgsfield.ai/generate` | Cinema Studio 4.0 Home (`Projects`, `My generations`, `My elements`, `My favorites`, `Community`) |
| `https://higgsfield.ai/generate/@<handle>/<project-slug>` | Cinema Studio Project Workspace (e.g. `/generate/@meticsmedia/test-ad`) |
| `https://higgsfield.ai/generate/@<handle>/<project-slug>?elements=1` | Project-scoped Elements Registry view |
| `https://higgsfield.ai/generate/@<handle>/<project-slug>?preview=<asset-uuid>` | Asset Detail Preview & Post-Production Drawer inside Cinema Studio |
| `https://higgsfield.ai/asset/all` | Global Assets Hub across all projects and standalone tools |

---

## 3. Pricing, Plans & Credit Economy

Observed on `/pricing` (`01_pricing_monthly.jpg`, `02_pricing_annual_features.jpg`):

![Pricing Monthly](./screenshots/01_pricing_monthly.jpg)
![Pricing Annual & Perks](./screenshots/02_pricing_annual_features.jpg)

### 3.1 Plan Tiers & Billing

Top controls include:
- **Segment Switcher:** `Individual plans` | `Business plans` (with promo badge `30-DAY UNLIMITED SEEDANCE 2.5`)
- **Helper:** `Not sure which plan?`
- **Billing Toggle:** `Monthly` / `Annual` (`30% OFF` badge)

| Plan | Target Audience | Monthly Price | Annual Price (Billed Annually) | Credits / Month | Advertised Capacity Equivalents | Key Perks (`FREE GENERATIONS` / `UNLIMITED MODELS`) |
|---|---|---|---|---|---|---|
| **STARTER** | For first-time AI creators | `$19/mo` | `$19/mo` ("No difference compared to monthly") | `270 credits/mo` (fixed) | `~135 Nano Banana Pro Generations` / `~15 Seedance 2.0 Fast videos` | `Higgsfield AI Influencer` (`10 free gens`), `Higgsfield Ads Studio` (`10 free gens`), `Higgsfield Genjutsu` (`No free gens`) |
| **PLUS** (`20% OFF`) | For everyday AI creation | `$59/mo` | `$47/mo` (Save `$144` vs monthly) | `1,200 credits/mo` (fixed) | `~600 Nano Banana Pro Generations` / `~80 Seedance 2.5 videos` | `Higgsfield AI Influencer` (`30 free gens`), `Higgsfield Ads Studio` (`10 free gens`), `Higgsfield Genjutsu` (`720p · 3 free gens`) |
| **ULTRA** (`23% OFF` · `BEST VALUE`) | For ambitious AI projects | `$129/mo` | `$99/mo` (Save `$360` vs monthly) | `3,000` / `6,000` / `9,000` (selectable tier slider) | At 3,000: `~1500 Nano Banana Pro Generations` / `~200 Seedance 2.5 videos` | `AI Influencer` (`30 free gens`), `Ads Studio` (`10 free gens`), `Genjutsu` (`720p · 3 free gens`), plus promo banner: Nano Banana 2 & Pro Unlimited for 7 days |
| **FOR TEAMS** (`UP TO 30% OFF`) | For agencies and small teams | — | From `$65` per seat/mo (Save up to 30% with annual billing) | `1,000+ credits/seat/mo` (`2–15 seats/workspace`, up to `37,500 credits/mo pooled`) | Shared workspaces & pooled credits | `30-DAY UNLIMITED SEEDANCE 2.5` (Business plans), `UNLIMITED MODELS`: `Nano Banana Pro` (`4K · 7-day unlimited`), `Seedream 5.0 Pro` (`2K · 7-day unlimited`), `Kling 3.0` (`7-day unlimited`), `Seedream 5.0 Pro` / `Kling 3.0` unlimited windows |

### 3.2 Observed Credit Costs & Pricing Mechanics

The UI calculates credit cost **live** on the `GENERATE` button, frequently displaying a crossed-out base price alongside a discounted/plan rate:

| Operation | Model / Settings | Observed Credit Cost | Source Screenshot |
|---|---|---|---|
| Image Generation (1x) | `GPT Image 2`, `16:9`, `High`, `2K`, `1/4` | `6.5` (crossed out `8.5`) | `09_create_image_workspace.jpg` |
| Image Generation (2x) | `GPT Image 2`, `16:9`, `High`, `2K`, `2/4` | `13` (crossed out `17`) | `14_image_batch_cost.jpg` |
| Image Generation (4x) | `Nano Banana Pro`, `3:4`, `1K`, `4/4` | `8` (`2` per image) | `30_cinema_image_models.jpg` |
| AI Cast Character Sheet (1x) | `AI Cast`, `2K`, `1/10` | `0.125` per sheet | `31_cinema_build_your_cast_modal.jpg` |
| AI Cast Character Sheet (4x) | `AI Cast`, `2K`, `4/10` | `0.5` (`4 × 0.125`) | `32_cinema_ai_cast_results.jpg` |
| Cinematic Locations | `Cinematic Locations`, `2K`, `4/10` | `299 free...` (promotional free quota) | `36_cinema_cinematic_locations_bar.jpg` |
| Create Video (Standalone) | `Kling 3.0` (`General`), `5s`, `720p`, Sound `On` | `10` | `22_video_controls_filled.jpg` |
| Motion Control | `Kling 3.0 Motion Control` | `7` | `19_motion_control_tab.jpg` |
| Text to Speech | `Seed Audio 1.0`, `1/4` | `0.4` | `25_audio_tts_filled.jpg` |
| Cinema Studio Video | `Cinema Studio 3.5`, `16:9`, `480p`, `5s`, `1/4`, Sound `On` | `17.5` (crossed out `30`) | `27_cinema_studio_home.jpg` |
| Video Upscale | `ByteDance Upscale`, `Standard`, `1080p`, `30fps` | `1.01` | `45_cinema_upscale_dialog.jpg` |

*Account balance delta check:* `30,059` starting credits (`08_profile_menu.jpg`) → `29,828` remaining credits (`48_profile_credits_after.jpg`).

---

## 4. Global Navigation, Explore Feed & Profile Menu

### 4.1 Top Navigation Bar

Left-to-right items across all Main App views (`03_explore_top.jpg`):
- **Brand Logo** (links to `/`)
- **Primary Tabs:** `Explore` | `Image` (hover mega-menu) | `Video` (hover mega-menu) | `Audio` (hover mega-menu) | `MCP` | `API` (`New`)
- **Vertical Divider**
- **Featured Verticals:** `Genjutsu` (`Top`) | `Katana` (`New`) | `AI Influencer` (`Free`) | `ChatGPT Plugin` (seen on pricing) | `Ads Studio` (`New`) | `Effects`
- **Right Utility Cluster:** Search (`🔍`), `Upgrade` (`30% OFF`), `Enterprise`, `Assets` (folder icon), Referral/Invite icon (`👤+`), User Avatar (opens Profile Drawer)
- **Pricing / Unauthenticated Bar (`01_pricing_monthly.jpg`):** `Pricing` (`30% OFF`), `Enterprise`, Language selector (`🌐`), `Login`, `Sign up`.

### 4.2 Explore Feed (`/`)

![Explore Top](./screenshots/03_explore_top.jpg)
![Explore Scrolled](./screenshots/04_explore_scrolled.jpg)

1. **Top Hero Carousel (3-column cards):**
   - `WAN 3.0 UNLIMITED` — *"Up to 30-second videos from text, image, video or audio. No limits"*
   - `HIGGSFIELD GENJUTSU` — *"One upload in. Endless new visions out."* (motion transfer & object swap)
   - `GENJUTSU API` — *"Motion transfer and object swap with one API call"* (`50% OFF DISCOUNT`)
2. **Promo Banner + 6-Tile Quick Launcher:**
   - Left banner: `UNLIMITED SEEDANCE 2.5 FOR 30 DAYS WITH 30% OFF` (on Scale Plan)
   - Right 3x2 grid:
     - `Seedance 2.5` (`TOP`, `Video`) — *"The most advanced video model"*
     - `AI Influencer` (`FREE`) — *"Build your next hype machine"*
     - `Higgsfield Genjutsu` (`FREE`) — *"One video, many versions"*
     - `Higgsfield MCP for Claude` — *"Generate images and videos in Claude"*
     - `Cinema Studio 4.0` — *"Create cinematic scenes effortlessly"*
     - `Supercomputer` — *"Agent powered by GPT-5 Astra"* (visible in contact sheet `02:13`)
3. **Lower Sections (`04_explore_scrolled.jpg`):**
   - `AI INFLUENCER — BUILD YOUR NEXT HYPE MACHINE` (`Create your own AI Influencer` CTA)
   - `Higgsfield Global Film Festival` (`FESTIVAL VOTING IS NOW OPEN`, `Audience Choice · $100 000` countdown timer)

### 4.3 Profile & Account Dropdown (`08_profile_menu.jpg`, `48_profile_credits_after.jpg`)

![Profile Menu](./screenshots/08_profile_menu.jpg)

- **Identity Header:** Avatar, Username (`meticsmedia`), Plan badge (`Starter Plan`)
- **Team Action:** `+ Add members`
- **Credits Widget:** `Credits` (`?` tooltip) + `30,059 left >` + segmented dot progress bar + `Top-up credits` (`Get` CTA button)
- **Navigation Links:**
  - `View profile`
  - `Manage Account`
  - `Affiliate program` (`New`)
  - `Join Community` (Discord icon)
  - `Language` (`English v` dropdown)
  - `Sign Out`

---

## 5. Pillar 1 — Image Generation Studio (`/ai/image`)

### 5.1 Image Hover Mega-Menu (`05_nav_image_menu.jpg`)

Two-column dropdown triggered on hovering `Image`:

![Image Mega-Menu](./screenshots/05_nav_image_menu.jpg)

| Features (Left Column) | Description | Models (Right Column) | Tagline / Badge |
|---|---|---|---|
| `Create Image` | Generate AI images | `Higgsfield Soul 2.0` (`TOP`) | Next generation ultra-realistic fashion visuals |
| `Cinematic Cameras` (`TOP`) | Image generation with camera controls | `Higgsfield Soul Cinema` | Cinematic Film-Grade Aesthetic |
| `Canvas` | Visual ideation meets repeatable AI workflows. | `GPT Image 2.5 Sunburst` | Exceptional quality, precise edits |
| `Soul Moodboard` | Turn your references into a focused moodboard | `GPT Image 2.5 Flare` | Stunning everyday images, fast |
| `Soul ID Character` | Create unique character | `Nano Banana 2.1` (`NEW`) | Google's next-gen flagship image model |
| `AI Influencer` | Create and manage your AI influencer | `Seedream 5.0 Pro` | Logically consistent images with intelligent visual reasoning |
| `Photodump` | Generate Your Aesthetic | `Nano Banana Pro` (`TOP`) | Best 4K image model ever |
| `Relight` | Lighting adjustment tool | `FLUX 3 Image` | Next-gen image generation and editing by Black Forest Labs |

### 5.2 Create Image Workspace (`09_create_image_workspace.jpg`)

![Create Image Workspace](./screenshots/09_create_image_workspace.jpg)

- **Top Right Controls:** `Filter`, `View` (grid/columns toggle)
- **Dismissible Promo Strip:** `BUILD YOUR NEXT HYPE MACHINE WITH FREE GENERATIONS` -> `Create your Influencer`
- **Masonry/Grid Feed:** Displays past image generations in the center canvas. Hovering a card reveals quick action icons (Recreate, Download, Like, etc.); after generating a new image, cards show quick buttons (`Reference`, `Animate`, `Create 3D scene`) as seen in `00:06:09`.
- **Floating Bottom Composer Bar:**
  - **Attached Reference Strip:** Displays thumbnails of attached references above the prompt textarea with an `×` remove button (`15_image_prompt_ready.jpg`).
  - **Prompt Textarea:** Placeholder `Describe the scene you imagine` (auto-expands vertically with scrollbar).
  - **Control Strip (left to right):**
    1. `+` (**References** button) — Opens the References Picker modal.
    2. `@` (**Elements** button) — Inserts saved `@element` references.
    3. **Model Selector** (e.g., `GPT Image 2 >`) — Opens searchable model drawer.
    4. **Aspect Ratio** (`16:9`, `3:4`, etc.)
    5. **Quality Tier** (`High`, etc. — diamond icon)
    6. **Resolution** (`2K`, `1K`, etc. — gem/resolution icon)
    7. **Batch Size Stepper** (`- 1/4 +`, scales up to 4 images per prompt and multiplies credit cost linearly: `1/4 -> 6.5`, `2/4 -> 13` in `14_image_batch_cost.jpg`)
  - **Primary CTA:** `GENERATE` button showing live credit cost (`8.5 -> 6.5`).

### 5.3 References Upload & Picker Modal (`10_references_upload_modal.jpg`)

![References Modal](./screenshots/10_references_upload_modal.jpg)

- **Source Tabs:** `Uploads` | `AI Influencer Free` | `Elements` | `Generations` | `Liked`
- **Sub-Filters:** `Recent` | `All` (left), `Sort by` (right)
- **Content Grid:** `Upload media` dropzone tile (opens OS file dialog) + selectable media tiles (clicking toggles selection with green border/checkmark and fires toast `Added to prompt box`).

### 5.4 Complete Image Model Picker Catalog (`11`–`13`)

![Image Models Top](./screenshots/11_image_models_list_top.jpg)
![Image Models Bottom](./screenshots/13_image_models_list_bot.jpg)

Searchable modal (`Search...`) listing **`Featured models`**:
1. `Higgsfield Soul 2.0` — Next generation ultra-realistic fashion visuals
2. `Higgsfield Soul Cinema` — Cinema-grade visual creation
3. `GPT Image 2.5 Sunburst` — Exceptional quality, precise edits
4. `GPT Image 2.5 Flare` — Stunning everyday images, fast
5. `Nano Banana 2.1` (`NEW`) — Google's next-gen flagship image model
6. `Seedream 5.0 Pro` — Logically consistent images with intelligent visual reasoning
7. `Seedream 5.0 Flash` — Fast image generation with intelligent visual reasoning
8. `Seedream 5.0 lite` (`UNLIMITED` badge) — Intelligent visual reasoning
9. `Seedream 4.5` — ByteDance's next-gen 4K image model
10. `Nano Banana Pro` — Google's flagship generation model
11. `Nano Banana 2 Lite` — Lightweight image generation at speed
12. `FLUX 3 Image` — Next-gen image generation and editing by Black Forest Labs
13. `Ideogram 4.5` (`NEW`) — High-resolution image generation by Ideogram
14. `Recraft V4.1` — Photorealistic and expressive image generation

### 5.5 Image Detail Inspector Dialog (`16_image_detail_dialog.jpg`)

![Image Detail Inspector](./screenshots/16_image_detail_dialog.jpg)

- **Left Pane:** Full preview canvas + bottom-right `Comments` toggle & `Fullscreen` button.
- **Right Sidebar:**
  - **Author Header:** Avatar, username (`meticsmedia`), `Author` label, `×` close button.
  - **Inspector Tabs:** `Info` | `Edit` | `Comments`
  - **Prompt Card:** Attached reference thumbnail(s) + full prompt text + `Copy` button.
  - **Primary CTA:** `Turn to video` (bridges directly into Video Generation with image as Start Frame).
  - **Secondary Actions:** `Recreate` | `Reference` | `Download` | `♡` (Like) | `↗` (Share) | `...` (Context menu).

---

## 6. Pillar 2 — Video Generation Studio (`/ai/video`)

### 6.1 Video Hover Mega-Menu (`06_nav_video_menu.jpg`)

![Video Mega-Menu](./screenshots/06_nav_video_menu.jpg)

| Features (Left Column) | Description | Models (Right Column) | Tagline / Badge |
|---|---|---|---|
| `Create Video` | Generate AI videos | `Seedance 2.5` (`TOP`) | Create cinematic videos up to 30 seconds |
| `Cinema Studio` | Cinematic video with AI director | `Higgsfield Genjutsu` (`NEW`) | Transfer motion or swap objects from a reference video |
| `Faceless Studio` | Start a faceless channel in one click | `Gemini Omni Flash 1.1` | Generate and edit video from any input |
| `3D Jutsu` (`NEW`) | Create 3D scenes and turn them into videos | `Kling 3.0` | Cinematic videos with audio |
| `Shorts Studio` | Turn your footage into ready-made shorts | `Kling Motion Control` | Transfer motion from video to image |
| `Higgsfield Explainer` | Turn any topic into an explainer video | `FLUX.3 Video` | Text, image, and video generation with synchronized audio |
| `Canvas` | Visual ideation meets repeatable AI workflows. | `MiniMax H3` | Create 2K videos from text, keyframes, or multimodal references |
| `Mixed Media` | Mixed-media video generation | `Wan 3.0` | Up to 30-second videos |

### 6.2 Create Video Tab (`/ai/video?model=kling3_0`)

![Create Video Workspace](./screenshots/17_create_video_workspace.jpg)
![Video Presets Drawer](./screenshots/20_video_presets_drawer.jpg)
![Start Frame Picker](./screenshots/21_video_start_frame_picker.jpg)
![Video Controls Filled](./screenshots/22_video_controls_filled.jpg)
![Video Result Player](./screenshots/23_video_result_player.jpg)

**Left Control Rail:**
1. **Mode Tabs:** `Create Video` | `Edit Video` | `Motion Control`
2. **Preset / Style Card:** Shows active preset preview (e.g., `GENERAL` / `Kling 3.0`) + `Change` button. Clicking `Change` (`20_video_presets_drawer.jpg`) opens the right-hand **Preset & Model Drawer** (`Seedance 2.5 NEW`, `Higgsfield Genjutsu NEW`, `Search`, visual cards: `GENERAL`, `BASEBALL GAME`, `NIGHTLINE`, `NEON CITY`, `LIRA`, `HUNTER`, etc. — *"250+ presets for camera control, framing, and high-quality VFX"*).
3. **Keyframe Slots:** `Start frame` (`Optional`) and `End frame` (`Optional`). Clicking opens the **Frame Picker Modal** (`21_video_start_frame_picker.jpg`) with `Uploads` (`Upload file` + uploaded items with hover trash/expand icons) and `Image Generations` + `Filter`.
4. **Multi-shot Toggle:** `Multi-shot` switch (`ⓘ` info tooltip).
5. **Prompt Box:** Placeholder `Describe your video, like "A woman walking through a neon-lit city". Add elements using @`.
6. **Prompt Modifiers (`22_video_controls_filled.jpg`):**
   - `Enhance on` (magic wand toggle — server-side prompt enhancement before generation)
   - Sound toggle (`On` — speaker icon for native synchronized audio generation on supported models like Kling 3.0)
   - `@ Elements` (attaches saved Characters/Locations/Props)
7. **Model & Output Settings:**
   - `Model`: `Kling 3.0 >`
   - `Duration`: `5s` (clock icon)
   - `Resolution`: `720p` (diamond icon)
8. **Action Button:** `Generate + 10`

**Right History / Output Pane:**
- Header: `History` | `How it works` tabs, Filter icon, Zoom slider, `List` / `Grid` view switch.
- Empty state: `MAKE VIDEOS IN ONE CLICK`, `UPLOAD IMAGE` / Paste from Clipboard quick dropzone, sample motion cards, Academy link.
- Processing & Completed state (`23_video_result_player.jpg`):
  - Left: Embedded HTML5 video player (`Play/Pause`, `Mute`, scrubber `0:00 / 0:05`, `Fullscreen`).
  - Right metadata card: Model badge (`Kling 3.0`), full prompt text, Start Frame thumbnail, chips (`720p`, `5.0s`, `16:9`, `Audio`), `Rerun`, `Copy`, `Delete` (plus hover Download button on video).

### 6.3 Edit Video Tab (`/ai/video/edit`)

![Edit Video Tab](./screenshots/18_edit_video_tab.jpg)

Left rail switches to `EDITING TOOLS` (*"Modify, restyle, change angles, transform"*):
1. **Edit Video** — *Make targeted changes*
2. **Extend Video** — *Generate a continuation*
3. **Reframe** — *Resize and reposition for any format*
4. **Upscale** — *Increase resolution*
5. **Remove Background** (`NEW`) — *Cut out the object*
6. **SDR to HDR** (`NEW`) — *Convert SDR footage to HDR*

### 6.4 Motion Control Tab (`/ai/video/motion?model=kling-3-motion-control`)

![Motion Control Tab](./screenshots/19_motion_control_tab.jpg)

- Header card: `MOTION CONTROL` (*"Control motion with video references"*) + `How it works` button
- Dual upload slots:
  1. `Add motion to copy` — *Video duration: 3–30 seconds*
  2. `Add your character` — *Image with visible face and body*
- Model: `Kling 3.0 Motion Control`
- CTA: `Generate + 7`
- Right pane: `RECREATE ANY [MOTION] WITH YOUR IMAGE` + *"Start by copying motion from library"* preset library.

---

## 7. Pillar 3 — Audio Generation Studio (`/audio`)

### 7.1 Audio Hover Mega-Menu (`07_nav_audio_menu.jpg`)

![Audio Mega-Menu](./screenshots/07_nav_audio_menu.jpg)

| Features (Left Column) | Description | Models (Right Column) | Description |
|---|---|---|---|
| `Text to Speech` | Generate speech from text | `Seed Audio 1.0` | Multi-speaker scenes with speech and ambience |
| `Voice Change` | Swap voices in any video | `Eleven v4` (`NEW`) | Expressive narration with stability and similarity controls |
| `Translate` | Translate and lip-sync your video into a new language | `Eleven v4 Turbo` (`NEW`) | Fast expressive speech with stability and similarity controls |
| | | `Eleven v3` | Emotion and delivery control via inline tags |
| | | `Qwen Audio 3.0` | Natural speech with voice, style, and emotion control |
| | | `MiniMax Speech 2.8 HD` | High-fidelity single-voice narration |
| | | `Seed Speech` | Multilingual speech across 30+ languages |

### 7.2 Text to Speech Workspace (`/audio`)

![Audio TTS Workspace](./screenshots/24_audio_tts_workspace.jpg)
![Audio TTS Filled](./screenshots/25_audio_tts_filled.jpg)
![Audio TTS Result](./screenshots/26_audio_tts_result.jpg)

**Left Control Rail (`Text to Speech` | `Voice Change` | `Translate`):**
1. **Voice Sample Upload (`Optional`):** `Upload media` — *"Up to 3 Voices/Audios or Image"* (for zero-shot voice cloning or character-matched speech).
2. **Script Textarea:** `Write exactly what the voice will read out loud. Type @ to reference attachments` (`ⓘ` tooltip).
3. **Model Selector:** `Seed Audio 1.0 >`
4. **Batch Size Stepper:** `- 1/4 +`
5. **Voice Details (`Optional`, 500 chars max):** Natural-language vocal direction prompt (e.g., *"Warm, friendly female voice, calm and happy."* — live counter `44/500`).
6. **Advanced Settings (`>`):** Collapsible accordion (as previewed in the right-hand feature card: `Speed`, `Pitch`, `Volume` sliders).
7. **CTA:** `Generate + 0.4`

**Right Output & Onboarding Pane:**
- Header: `History` | `How it works` tabs + `Filters` button.
- Empty state showcases preset voices (`Anna Female Voice`, `Kobbie Male Voice`, `Wilder Male Voice`, `Josh Male Voice`, `Chloe Female Voice`) and voice-prompting examples (`Text to Speech` | `Voice Change` | `Dubbing`).
- Result state (`26_audio_tts_result.jpg`): Date-grouped (`October 14, 2026`) horizontal audio card with `Play/Pause`, model name (`Seed Audio 1.0`), script snippet, interactive waveform scrubber, `Heart` (Like), `Copy`, `Download` (`Preparing download...`), and `...` menu.

---

## 8. Cinema Studio 4.0 (`/generate`) — End-to-End Director Workspace

Cinema Studio is Higgsfield's flagship multi-shot production workspace for maintaining character, location, and prop continuity across an entire film or commercial.

### 8.1 Cinema Studio Shell & Workspace Switcher (`27_cinema_studio_home.jpg`, `46_cinema_switcher_menu.jpg`)

![Cinema Studio Home](./screenshots/27_cinema_studio_home.jpg)
![Cinema Studio Switcher](./screenshots/46_cinema_switcher_menu.jpg)

- **Top-Left App Switcher:** `Cinema Studio` dropdown switches back to `Higgsfield AI` (main app), alongside a sidebar collapse toggle.
- **Global Cinema Studio Sidebar:**
  - `Home`
  - `My generations`
  - `My elements`
  - `My favorites`
  - `Community`
  - `Projects` section (Search `🔍`, Sort `↕`, `+ New project`, list of recent projects e.g. `Test Ad`)
  - Onboarding card: `Learn to make movies — Practical workflows from working AI filmmakers`
  - `All projects >`
  - Bottom: `Upgrade (30% OFF)` + User workspace profile (`Metics`) + Notification bell.
- **Home Hero:** Showcase carousel (`ZEPHYR`, `THE CULLY HILL BOYS`, `HELL GRIND`), headline `BRING YOUR STORIES TO LIFE`, and direct Quick-Generate composer bar.

### 8.2 New Project Modal & Project Workspace (`28`, `29`)

![New Project Modal](./screenshots/28_cinema_new_project_modal.jpg)
![Cinema Project Workspace](./screenshots/29_cinema_project_workspace.jpg)

- **New Project Modal (`28_cinema_new_project_modal.jpg`):**
  - Editable project title input (`My project` placeholder -> `Test Ad`)
  - Visibility badge: `🔒 Private project`
  - Team collaboration upsell: `Want to work with your team? Upgrade your plan to invite people` + `Upgrade` button
  - `Create` button -> navigates to `/generate/@<username>/<project-slug>` (`Project created.` toast).
- **Project Left Sidebar (`29_cinema_project_workspace.jpg`):**
  - `< Back` button + Project switcher header (`Test Ad` `⋮`)
  - `Project brief`
  - `Settings`
  - `@ Elements`
  - `Tools` (collapsible):
    - `Canvas` (node-based visual workflow editor)
    - `Chat` (conversational assistant)
    - `AI Director` (automated directorial assistant)
  - `Folders` (Search `🔍`, Sort `↕`):
    - `All assets` (badge count)
    - `Trash` (badge count)
- **Project Top Toolbar:** `Filter`, `View`, Model/Type filter pill (`# v`), `Upload`, `Share`, `Publish`.

### 8.3 Cinema Studio Image Mode: `AI Cast`, `Soul Cast`, & `Cinematic Locations`

Switching the bottom-left vertical mode toggle from `Video` to `Image` reveals Cinema Studio's specialized pre-production models (`30_cinema_image_models.jpg`):

![Cinema Image Models](./screenshots/30_cinema_image_models.jpg)

**`Cinematic models` (Project Pre-Production):**
1. **`AI Cast`** — *Expressive faces and detailed styling*
2. **`Cinematic Locations`** — *Rich environments with cinematic lighting*
3. **`Higgsfield Soul Cinema`** — *Cinema-grade visual creation*

Plus **`Featured models`** (`Higgsfield Soul 2.0`, `GPT Image 2.5 Sunburst`, `GPT Image 2.5 Flare`, `Nano Banana 2.1`, `Seedream 5.0 Pro`, etc.).

#### `AI Cast` & `CREATE YOUR SOUL CAST` Wizard (`31`, `32`)

![Create Your Soul Cast Modal](./screenshots/31_cinema_build_your_cast_modal.jpg)
![AI Cast 3-Panel Turnaround Results](./screenshots/32_cinema_ai_cast_results.jpg)

- Selecting `AI Cast` switches the composer to `Describe your character`, adds `2K` resolution + `1/10` batch stepper (`0.125` credits/sheet), and adds a **`Build Your Cast`** button.
- Clicking **`Build Your Cast`** opens the **`CREATE YOUR SOUL CAST`** wizard (*"Build your film's cast from scratch - genre, budget, appearance, and every detail in between."*):
  - **8 Structured Step Tabs:** `Genre` | `Budget in millions` | `Era` | `Archetype` | `Identity` | `Physical Appearance` | `Details` | `Outfit`
  - **Top Action:** `Randomize` button
  - **Visual Grid Selection:** Rich thumbnail cards (e.g., `Action`, `Adventure`, `Comedy`, `Drama`, `Thriller`, `Horror`, Sci-Fi, Fantasy, War, Western, etc.)
- **Generated Output (`32_cinema_ai_cast_results.jpg`):** `AI Cast` automatically generates a **3-panel character turnaround sheet** on a neutral grey studio-free background:
  1. Front full-body pose
  2. Back full-body pose
  3. Large 3/4 close-up portrait

#### `Cinematic Locations` (`36_cinema_cinematic_locations_bar.jpg`)

![Cinematic Locations Bar](./screenshots/36_cinema_cinematic_locations_bar.jpg)

Selecting `Cinematic Locations` updates the composer bar with:
- Prompt placeholder: `Describe your location`
- Batch stepper up to `10` (`4/10`)
- **`Color transfer`** (`NEW`) — Palette/color-grade reference picker
- **`Camera`** (`Lens · Auto`) — Camera & lens configuration widget (same cinema rig options detailed in `ref/`)
- Output resolution: `2048x1152` (`Cinema Studio Soul Location` model recorded in Inspector `37_cinema_location_detail_menu.jpg`).

### 8.4 Elements Registry & `New element` Dialog (`33`–`40`)

Elements are reusable, `@mention`-able identity locks (Characters, Locations, Props) persisted at the project/workspace level.

![Card Context Menu](./screenshots/33_cinema_card_context_menu.jpg)
![New Element Character](./screenshots/34_cinema_new_element_character.jpg)
![New Element Scrolled Fields](./screenshots/35_cinema_new_element_scrolled.jpg)
![Location Inspector Menu](./screenshots/37_cinema_location_detail_menu.jpg)
![Project Elements Page](./screenshots/39_cinema_elements_page.jpg)
![New Element Category Dropdown](./screenshots/40_cinema_new_element_prop.jpg)

#### Creating an Element (2 Entry Paths)
1. **From any generated card or inspector (`33`, `37`):** Click `...` -> `Create element` -> `Image element` or `Video element`.
   - *Card `...` menu items (`33`):* `Open`, `Select`, `Turn to video`, `Reference`, `Create element` (`Image element` / `Video element`), `Assign to element`, `Additional`, `Like`, `Share`, `Publish`, `Download`.
   - *Inspector `...` menu items (`37`):* `Publish`, `Move to`, `Copy to`, `Create element`, `Assign to element`, `Send to Canvas`, `Copy image`, `Copy image URL`, `Delete`.
2. **From `@ Elements` page (`39`):** Click `+ Add new` (or `Import` for bulk/CSV import).

#### `New element` Modal Schema (`34`, `35`, `38`, `40`)
- **Left Pane (Visual Reference Tray):**
  - Main preview image/video + multi-angle reference thumbnail strip with `+` button to add additional angles/states
  - Quick image tools: `Swap/Replace` (`🔄`), `Expand/Crop`, `Delete` (`🗑️`)
- **Right Pane (Metadata Form):**
  - `Category`: Dropdown (`Auto`, `Character`, `Location`, `Prop`)
  - `Name`: Display name (e.g., `Maya Larkin`, `Seabreeze Boardwalk Cafe`, `Driftline Sparkling Water`)
  - `Version`: Optional version tag (`e.g. v1`)
  - `Element ID`: Auto-slugified `@`-mention handle (e.g., `@maya-larkin`, `@seabreeze-boardwalk-cafe`, `@prop_driftline-sparkling-water`)
  - `Description`: Optional text descriptor
  - `Performer`: Dropdown (`No performer` — links actor/likeness performer profile)
  - `Status`: Dropdown (`No status` — e.g. Active / Draft)
  - `CUSTOM PROPERTIES`: `+ Add custom property` (extensible key/value attributes)
  - Footer: `Cancel` / `Create`

#### Elements Management View (`?elements=1`, `39_cinema_elements_page.jpg`)
- **Filter Tabs:** `All` | `Characters` | `Locations` | `Props`
- **Top Actions:** `Import` | `+ Add new` | `Search` | `Filter` | `View`
- **Right Sidebar:** `All elements`, `Status` (`Active`, `Drafts`), `Folders` (`+ Add folder`)

### 8.5 Cinema Studio Video Mode (`Cinema Studio 3.5`) & `@Element` Composition (`41`–`42`)

![At Mention Autocomplete](./screenshots/41_cinema_video_at_mentions.jpg)
![Video Prompt with Attached Elements](./screenshots/42_cinema_video_prompt_elements.jpg)

Switching the bottom-left toggle to `Video` reveals the Director Bar:
1. **Top Director Pills (`29`, `41`):**
   - `Genre: General`
   - `Style: Auto`
   - `Camera: Auto`
2. **Inline `@` Autocomplete (`41`):** Typing `@` in `Describe your scene - use @ to add characters & locations` opens a floating picker listing project elements with thumbnails (`prop_driftline-sparklin...`, `seabreeze-boardwalk...`, `maya-larkin`).
3. **Structured Multi-Element Prompt (`42`, `43`):** Selecting elements inserts highlighted `@element-id` chips inline in the prompt **and** pins their thumbnails in the attachment tray above the prompt:
   > `@maya-larkin sits at the counter of the @seabreeze-boardwalk-cafe , holding one @prop_driftline-sparkling-water in her hand, no other cans in the scene, takes a slow sip and smiles at the camera. Slow zoom in.`
4. **Bottom Controls:**
   - `+` (Upload/Attach) | `@` (Insert Element)
   - Model: `Cinema Studio 3.5 >`
   - Aspect Ratio: `16:9`
   - Resolution: `480p` (recommended for low-cost motion/blocking drafts before upscaling!)
   - Duration: `5s`
   - Batch: `1/4`
   - Sound: `On`
   - `GENERATE` (`17.5`, crossed out `30`)

### 8.6 Video Result Inspector, Post-Production `Edit` Menu & `Upscale` Dialog (`43`–`45`)

![Cinema Video Inspector](./screenshots/43_cinema_video_result_inspector.jpg)
![Cinema Video Edit Menu](./screenshots/44_cinema_video_edit_menu.jpg)
![Upscale Dialog](./screenshots/45_cinema_upscale_dialog.jpg)

1. **Video Preview & Inline Player (`43`):**
   - Floating video toolbar over playback canvas: `Edit` | `Extend` | `Trim`
   - Playback bar: `Play/Pause`, `1x` speed, `Mute`, `0:04 / 0:05` duration, `Status`, `Comments`, `Fullscreen`
   - Right `Info` Tab: `PROMPT` (with highlighted `@tags` & `Copy`), `DETAILS` (`Feature: Cinema Studio Video`, `Genre: General`, `Duration: 5s`, `Aspect Ratio: 16:9`, `Sound: On`), `Recreate`, `Reference`, `Download`, `Like`, `Share`, `...`.
2. **Inspector `Edit` Tab (`44`):**
   - `Edit video`
   - `Reframe`
   - `Upscale`
   - `Remove Background`
   - `Change scene`
   - `Relight` (`NEW`)
   - `Edit Color Palette` (`NEW`)
3. **`Upscale` Sub-Dialog (`45`):**
   - **Header:** `<` Back, `Upscale`, `×` Close
   - **MODEL (`Reset`):** `ByteDance Upscale` (*"High-fidelity video upscaling up to..."*)
   - **Settings:**
     - `Model version`: `Standard` | `Pro`
     - `Resolution`: `1080p` | `2K` | `4K` | `8K`
     - `FPS`: `30fps` | `60fps`
     - `Preset`: `Commo` | `AIGC` | `Short Serie` | `UGC` | `Old Film`
   - **CTA:** `Upscale 1.01` (outputs to global `Assets` -> `Enhanced` rather than cluttering the project timeline).

---

## 9. Global Assets Hub (`/asset/all`)

![Global Assets Hub](./screenshots/47_assets_page.jpg)

Accessible from the top nav (`Assets`) in the main Higgsfield AI shell:
- **Left Navigation Buckets (with live item counts):**
  - `Assets` (`98`) — Unified chronological feed grouped by date (`Today`)
  - `Projects` (`1`) — Cinema Studio projects
  - `Favourites` (`0`) — Liked/starred generations
  - `Elements` (`3`) — All saved `@elements`
  - `Trash` (`37`) — Soft-deleted items
  - **Tools Filter Section:**
    - `Images` (`94`)
    - `Video` (`2`)
    - `Audio` (TTS/Voiceover generations)
    - `Enhanced` (`1`) — Upscaled/post-processed outputs (e.g., the `1080p` upscaled Cinema Studio clip)
- **Top Controls:** `Search`, `Filter`, `View` (grid/list density).

---

## 10. Reverse-Engineered Architecture & Data Model (Study Blueprint)

From observing every UI flow, URL parameter, and state transition in the tutorial, Higgsfield can be reverse-engineered into the following core subsystems for study and implementation (e.g., in `TechLIT-Movie-Studio`):

### 10.1 Core Domain Entities (ER Diagram)

```mermaid
erDiagram
    WORKSPACE ||--o{ PROJECT : owns
    WORKSPACE ||--o{ ASSET : stores
    WORKSPACE ||--|| CREDIT_LEDGER : tracks
    PROJECT ||--o{ ELEMENT : scopes
    PROJECT ||--o{ GENERATION_JOB : contains
    PROJECT ||--o{ FOLDER : organizes
    ELEMENT ||--o{ ELEMENT_MEDIA : has_angles
    GENERATION_JOB ||--o{ ASSET : produces
    GENERATION_JOB }o--o{ ELEMENT : references_via_at_tag
    ASSET ||--o{ POST_PROCESS_JOB : triggers

    ELEMENT {
        uuid id
        string element_id "e.g. @maya-larkin"
        enum category "Auto | Character | Location | Prop"
        string name
        string version "e.g. v1"
        text description
        uuid performer_id
        enum status "Active | Draft | None"
        jsonb custom_properties
    }

    GENERATION_JOB {
        uuid id
        enum modality "image | video | audio | upscale"
        string model_id "e.g. kling3_0, cinema_studio_3_5"
        text raw_prompt
        text enhanced_prompt
        jsonb director_controls "genre, style, camera, lens"
        jsonb output_params "aspect_ratio, resolution, duration, fps, batch_size, audio_on"
        decimal credit_cost
        enum state "queued | processing | completed | failed"
    }
```

### 10.2 Key Architectural Patterns Observed

1. **Unified Multi-Model Router (`?model=<id>` + Capability Schema):**
   - Each model (`gpt_image_2`, `nano_banana_pro`, `kling3_0`, `cinema_studio_3_5`, `seed_audio_1_0`, `bytedance_upscale`) declares supported controls dynamically in the bottom/left composer bar.
   - Example: Switching from `Nano Banana Pro` to `AI Cast` swaps Aspect Ratio controls for `Build Your Cast` (`Create Your Soul Cast`) and changes batch limits (`1/4` -> `1/10`) and credit unit cost (`2` -> `0.125`). Switching to `Cinematic Locations` surfaces `Color transfer` and `Camera` lens pills.

2. **`@Element` Identity-Lock & Prompt Compilation Pipeline:**
   - Elements separate **visual identity** (multi-panel reference images + optional video) from **scene action** (natural-language prompt).
   - Typing `@maya-larkin` does two things simultaneously in the UI:
     1. Inserts a structured token (`@maya-larkin`) into the prompt string.
     2. Binds the element's reference asset(s) to the job's multimodal `references[]` array (displayed as thumbnails above the prompt box).
   - On submission, `Enhance on` optionally rewrites/expands the user prompt while preserving `@tag` bindings, and injects `Genre` / `Style` / `Camera` tokens (in Cinema Studio) before dispatching to the underlying video/image model.

3. **Draft-First + Post-Process Upscale Economics:**
   - Cinema Studio defaults video drafts to **`480p`** (`17.5` credits) so directors can verify character consistency, blocking, and motion cheaply.
   - Only winning takes are sent to **`Edit -> Upscale` (`ByteDance Upscale`, `1.01` credits)** to render `1080p`/`2K`/`4K`/`8K` at `30fps`/`60fps`, routing the output to `Assets -> Enhanced`.

4. **Non-Destructive Cross-Modal Bridging:**
   - Every generated artifact exposes direct modality handoffs:
     - `Image` -> `Turn to video` (populates Video `Start frame`)
     - `Image` -> `Reference` (populates Image `references[]`)
     - `Image/Video` -> `Create element` (`Image element` / `Video element`)
     - `Image/Video` -> `Send to Canvas` (pushes asset onto node-based Canvas)
     - `Video` -> `Edit` / `Extend` / `Trim` / `Upscale` / `Reframe` / `Remove Background` / `Relight` / `Edit Color Palette`

5. **Async Job & Optimistic Card Feed:**
   - Submitting `Generate` immediately deducts/reserves credits, inserts a `Processing` placeholder card with a `Cancel` action (`00:09:20`), streams progress/preview, and persists completed outputs with full reproducibility metadata (`PROMPT`, `Start frame`, `Model`, `Genre`, `Duration`, `Aspect Ratio`, `Sound`) to power one-click **`Rerun`** / **`Recreate`**.

---

## 11. Appendix: Supplementary Workspace Reference Notes (`ref/`)

The repository's [`ref/`](./ref/) folder already contains deep-dive captures of Cinema Studio's sub-dialogs (`Film setup`, `Camera`, `Color palette`, `Lighting`) and prompt-engineering skill specs (`LIRA SKILL.md`, `CINEDANCE HIGGSFIELD SKILL.md`, `ACTING SKILL.md`) that complement the video walkthrough above:

- **Cinema Studio Director Modals (from [`ref/sampleHigsfirld.pdf`](./ref/sampleHigsfirld.pdf) & [`ref/.sampleHigsfirld.extracted.txt`](./ref/.sampleHigsfirld.extracted.txt)):**
  - `Film setup`: `Genre` (`Auto`, `Comedy`, `Action`, `General`, `Epic`, `Drama`, `Noir`, `Horror`), `Era` (`Auto`, `1960`–`2020 Modern`), `Tempo` (`Auto`, `Chaotic`, `Dynamic`, `Calm`, `Single Shot`).
  - `Camera`: `Setup` (`Camera`: Modern, 35mm Film Modern, 8mm, DVC Camcorder; `Lens`: Clean Sharp, Anamorphic, Vintage Anamorphic, Warm Vintage, Halation Vintage; `Aperture`: Wide Open, Deep Focus, Moderate) and `Movement` (25+ camera motion presets including `Zoom in`, `Robot arm`, `Tilt up`, `Rack focus`, `Pan right`, `Crane down`, `Dolly in`, `Crash zoom`, `Whip pan`, `Bullet time`, `Helicopter shot`, etc.).
  - `Color palette` & `Lighting`: Custom 3D light-position rig (`Color`, `Brightness`, `Softness`, quick axes `Top/Front/Right/Left/Back/Bottom`, `Save as preset`) and lighting presets (`Practicals`, `Window`, `Overhead flat`, `Contre-jour`, `Soft cross`, `Silhouette`).
- **Prompting Architecture Rules (from `ref/` skills):**
  - Separate **Image prompts** (neutral grey flat-lit 3-panel character sheets, empty hands, anti-CG wording via `LIRA`) from **Video prompts** (first-frame spatial occupancy lock, FOV in degrees, motivated light, physics, audio silence padding via `CINEDANCE`).
