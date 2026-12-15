export const approvedMediaModels = [
  { id: "minimax_h3_image", label: "MiniMax H3 Image", modality: "image" },
  { id: "gpt_image", label: "GPT Image", modality: "image" },
  { id: "minimax_h3_ref2va", label: "MiniMax H3 Ref2VA", modality: "video_audio" },
  { id: "minimax_h3_fl2va", label: "MiniMax H3 FL2VA", modality: "video_audio" }
] as const;

export const mainNavigation = [
  { href: "/", label: "Home" },
  { href: "/image", label: "Image" },
  { href: "/video", label: "Video" },
  { href: "/audio", label: "Audio" },
  { href: "/studio", label: "Cinema Studio" }
] as const;

export const quickLinks = [
  {
    href: "/image",
    title: "Image Studio",
    description: "Create character sheets, locations, props, keyframes, and edits with H3 Image or GPT Image.",
    badge: "Image"
  },
  {
    href: "/video",
    title: "Video Studio",
    description: "Direct Ref2VA shots, FL2VA keyframes, native audio, motion references, and deterministic edits.",
    badge: "Video"
  },
  {
    href: "/audio",
    title: "Dialogue & Voice",
    description: "Prepare exact dialogue, authorized voice references, localization, and editorial audio derivatives.",
    badge: "Audio"
  },
  {
    href: "/studio",
    title: "Cinema Studio",
    description: "Run project-scoped Elements, Canvas, shot cards, continuity, and sequence production.",
    badge: "Studio"
  }
] as const;

export const projects = [
  {
    slug: "test-ad",
    title: "Test Ad",
    genre: "General",
    status: "Pilot ready",
    updated: "Today"
  },
  {
    slug: "warehouse-noir",
    title: "Warehouse Noir",
    genre: "Noir",
    status: "Draft",
    updated: "Yesterday"
  }
] as const;

export const mediaItems = [
  { id: "asset-001", title: "Maya Larkin turnaround", label: "2K", kind: "image" },
  { id: "asset-002", title: "Boardwalk cafe daylight", label: "4K", kind: "image" },
  { id: "asset-003", title: "Driftline product pass", label: "2K", kind: "image" },
  { id: "asset-004", title: "Counter sip — Ref2VA", label: "768p", kind: "video" },
  { id: "asset-005", title: "Opening keyframe", label: "FL2VA", kind: "video" },
  { id: "asset-006", title: "Voice reference extract", label: "WAV", kind: "audio" }
] as const;

export const assetBuckets = [
  { id: "assets", label: "Assets", count: 98 },
  { id: "projects", label: "Projects", count: 2 },
  { id: "favourites", label: "Favourites", count: 12 },
  { id: "elements", label: "Elements", count: 6 },
  { id: "trash", label: "Trash", count: 4 }
] as const;

export const elementReferences = [
  { id: "char", label: "@char_Maya_v1", color: "linear-gradient(135deg,#8d6e63,#263238)" },
  { id: "loc", label: "@loc_Boardwalk_Day_v2", color: "linear-gradient(135deg,#4fc3f7,#0d47a1)" },
  { id: "prop", label: "@prop_Driftline_v1", color: "linear-gradient(135deg,#42a5f5,#1565c0)" }
] as const;
