# Phase 02 — Projects, Elements, and Assets

## Objective

Implement the durable creative library: projects, versioned Elements, reference media, generated artifacts, folders, favorites, soft deletion, import/export, and the global Assets hub.

## Dependencies

- Phases 00–01.
- Project shell and shared media components.
- PostgreSQL, object storage, and FFmpeg/FFprobe worker.

## Deliverables

- Project creation, settings, membership, and archive.
- Character/Location/Prop Element editor with multi-angle/state media.
- Immutable Element versions and stable `@` handles.
- Asset upload, media inspection, proxy generation, lineage, and rights metadata.
- Card/inspector actions for Create Element, Assign, Reference, Send to Canvas, Download, and Delete.
- Global Assets page with buckets and filters.
- CSV import/export and the numbered project exchange tree.

## 1. Implement the domain model

Create these records:

```text
Project
ProjectMember
Folder
Element
ElementVersion
ElementMedia
Asset
AssetVersion
AssetBlob
AssetLineage
Favorite
RightsRecord
Performer
ImportJob
ExportJob
```

### Project

Store UUID, workspace, slug, title, visibility, synopsis, status, owner, active story revision, settings, budget, and execution mode. New projects are private and local by default. Slug changes create redirects; API relationships always use UUID.

### Element

Store category, name, immutable handle, current approved version, performer, creative status, custom properties, folder, and rights summary. Categories are `character`, `location`, and `prop`; an import can propose a category but requires confirmation when uncertain.

### ElementVersion

Store version label, descriptor, state, structured attributes, acting profile reference, voice profile reference, parent version, approval, and revision hash. A version's media and descriptor are immutable after approval. Create a new version for changed wardrobe, damage, wetness, weather, time, or identifying features.

### Asset and AssetVersion

Asset is the logical media item; AssetVersion identifies immutable content. Store kind, project, source job, parent asset, original filename, media metadata, checksum, storage keys, review status, rights status, and deleted-at timestamp. Store original, proxy, thumbnail, waveform, and manifest as separate blobs.

## 2. Build project creation and settings

Follow screenshots `28`–`29`:

1. New Project dialog accepts title and visibility.
2. Create the Project Constitution and default Story/World/Cast records in one transaction.
3. Create default folders for characters, locations, props, and rejected versions.
4. Route to `/p/[projectSlug]` and show the empty-state composer.
5. Add project menu actions: rename, duplicate structure, archive, export, and permissions.
6. Settings exposes brief, providers, rights, budget, cloud policy, retention, and danger-zone archive.

Duplicating a project copies structure and references only after rights checks; it does not duplicate generated media bytes or job history.

## 3. Build the Element editor

Follow `34`, `35`, `38`, and `40`.

### Layout

- Large preview on the left with a thumbnail strip for additional angles and states.
- Replace, crop/reframe, and delete actions below the media.
- Scrollable metadata form on the right.
- Footer with Cancel and Create/Save new version.

### Fields

- Category: Character, Location, or Prop.
- Name and optional version label.
- Auto-generated Element ID with collision check.
- Descriptor text.
- Performer/likeness link.
- Creative status: draft, approved, in production, or locked.
- Custom key/value properties with typed values.
- State fields for wardrobe, damage, dirt, wetness, weather, and time as applicable.
- Rights status and authorization attachment.

Generate readable handles such as `@char_CB_Kel_v9`, `@loc_CB_warehouse_s6_v2`, and `@prop_CB_fieldRecorder_s26_v2`. The database stores an immutable UUID separately from the display handle.

### Validation

- Require at least one approved visual reference before an Element can be used in generation.
- Require rights approval for real-person image or voice references.
- Require unique handles within the workspace.
- Reject executable uploads, path traversal, malformed media, excessive decoded dimensions, and oversized files.
- Prevent editing an approved version; offer `Save as new version`.

## 4. Implement Element creation from any media

Reference `33` and `37`:

- Card menu: Open, Select, Turn to video, Reference, Create element, Assign to element, Send to Canvas, Like, Share, Download, and Delete.
- Create element opens the editor with the selected media already attached.
- Assign to element adds media to a new ElementVersion after the user selects state/version.
- Turn to video opens the Video Studio with the asset as a first-frame candidate; FL2VA is selected only when exact keyframe behavior is requested.
- Reference adds the immutable asset version to the current composer's reference tray.
- Send to Canvas creates an Element/Asset node without starting a job.

Every action carries the source asset version into the next operation.

## 5. Implement upload and media processing

1. Client requests an upload session with filename, size, MIME, project, and checksum.
2. API validates quota and returns a short-lived upload target.
3. Client uploads to a temporary key and calls complete.
4. Worker verifies actual bytes and checksum, sniffs media type, and scans the file.
5. FFprobe extracts streams, dimensions, FPS, duration, audio, and color metadata.
6. Worker creates a safe proxy, thumbnail, and audio waveform as needed.
7. API commits AssetVersion and emits an asset-created event.
8. Failed uploads remain quarantined and expire automatically.

Support JPEG, PNG, WebP, common MP4/MOV mezzanine formats, WAV, and MP3 after validating the actual codec. Enforce configurable byte, pixel, duration, and per-project limits.

## 6. Build the global Assets hub

Follow `47_assets_page.jpg`:

- Left buckets: Assets, Projects, Favorites, Elements, and Trash with live counts.
- Type filters: Images, Video, Audio, and Enhanced.
- Date-grouped responsive media grid.
- Search across name, handle, prompt, shot, and metadata through a bounded indexed search service.
- Filters for project, type, review, rights, provider, workflow, date, and state.
- Grid/list density and selection mode.
- Bulk move, favorite, export, rights review, and soft delete.

`Enhanced` contains deterministic post-processed outputs with lineage to the original. Trash is a soft-delete view with restore and retention countdown. Permanent deletion requires a separate permission and a dependency check.

## 7. Add folders, favorites, and sharing

- Folder membership is many-to-many so an asset can appear in project and review collections without copying bytes.
- Favorites are per user; approvals are per project and never inferred from a favorite.
- Share links are read-only, expiring, optionally password-protected, and restricted to selected derivatives.
- Publish requires rights and review approval; public pages show only explicitly published derivatives and approved metadata.

## 8. Implement import/export

CSV Element import columns:

```text
id,category,name,handle,version,descriptor,state,status,performer_id,rights_id,folder,custom_properties_json,media_manifest
```

Validate the entire file, show a row-level error report, and require confirmation before committing. Preserve IDs for trusted project restores; generate new IDs for imports into another workspace and maintain an ID map.

Implement the numbered exchange tree from `AI_MOVIE_STUDIO.md`, including Constitution, Story, Script, Bibles, References, Skills, Assets, Breakdown, Production, Edit, and Delivery. Spreadsheet exports carry UUIDs and version hashes. Rejected versions remain in the archive.

## 9. API endpoints

```text
POST   /v1/projects
GET    /v1/projects/{id}
PATCH  /v1/projects/{id}
POST   /v1/projects/{id}/elements
POST   /v1/elements/{id}/versions
POST   /v1/elements/{id}/media
GET    /v1/elements?project_id=&category=&status=&query=
POST   /v1/uploads
POST   /v1/uploads/{id}:complete
GET    /v1/assets?project_id=&kind=&bucket=&cursor=
POST   /v1/assets/{id}:create-element
POST   /v1/assets/{id}:assign-element
POST   /v1/assets/{id}:favorite
POST   /v1/assets/{id}:trash
POST   /v1/assets/{id}:restore
POST   /v1/projects/{id}/imports
POST   /v1/projects/{id}/exports
```

All list endpoints use cursor pagination and consistent filter semantics. Mutations require idempotency keys and workspace/project authorization.

## Acceptance gate

- [ ] A user can create a private local-mode project and see it in Cinema home.
- [ ] Character, Location, and Prop Elements support multi-angle media and immutable versions.
- [ ] Approved Element versions cannot be overwritten.
- [ ] Upload validation rejects a spoofed MIME type and incorrect checksum.
- [ ] A generated/uploaded card can become an Element and then an `@` reference without losing lineage.
- [ ] Global Assets filters, counts, favorites, trash, and restore agree with PostgreSQL.
- [ ] CSV and project-tree export/import round-trip without duplicate IDs or lost media references.
- [ ] Rights-blocked media cannot enter a generation reference manifest.
- [ ] Project members see only assets allowed by their role and share-link scope.
