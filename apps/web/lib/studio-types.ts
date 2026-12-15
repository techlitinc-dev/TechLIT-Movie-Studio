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
