export interface Project {
  id: string;
  workspace_id: string;
  slug: string;
  title: string;
  desired_mode: "local" | "cloud";
  status: string;
  created_at: string;
}

export interface AssetVersion {
  id: string;
  version: number;
  filename: string;
  content_type: string;
  byte_size: number;
  sha256: string;
  media_metadata: Record<string, unknown>;
}

export interface Asset {
  id: string;
  workspace_id: string;
  project_id: string | null;
  kind: "image" | "video" | "audio" | string;
  name: string;
  review_status: string;
  rights_status: string;
  deleted_at: string | null;
  favorite: boolean;
  version: AssetVersion;
}

export interface ElementRecord {
  id: string;
  workspace_id: string;
  project_id: string;
  category: "character" | "location" | "prop" | string;
  name: string;
  handle: string;
  performer: string | null;
  creative_status: string;
  current_version_id: string | null;
  current_approval_status: string | null;
  current_descriptor: string | null;
}

export interface StoryDocument {
  id: string;
  project_id: string;
  doc_type: string;
  title: string;
  revision: number;
  content: Record<string, unknown>;
  status: "draft" | "locked" | string;
  content_hash: string;
}

export interface ShotCard {
  id: string;
  project_id: string;
  scene_id: string;
  shot_id: string;
  status: string;
  stale: boolean;
  material: Record<string, unknown>;
  direction: Record<string, unknown>;
  camera: Record<string, unknown>;
  edit: Record<string, unknown>;
  execution: Record<string, unknown>;
  content_hash: string;
}

export interface PromptVersion {
  id: string;
  project_id: string;
  shot_card_id: string;
  lane: "image" | "video" | "acting" | string;
  revision: number;
  content: string;
  prompt_hash: string;
  source_hash: string;
  audit: Record<string, unknown>;
  approval_status: string;
  stale: boolean;
}
