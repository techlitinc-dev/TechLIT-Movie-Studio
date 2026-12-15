export type PlaceholderKind = "image" | "video" | "audio";

export function mediaPlaceholder(kind: string): string {
  const normalized: PlaceholderKind =
    kind === "video" ? "video" : kind === "audio" ? "audio" : "image";
  return `/placeholders/${normalized}-placeholder.webp`;
}

export const heroPlaceholder = "/placeholders/hero-placeholder.webp";
export const projectPlaceholder = "/placeholders/project-placeholder.webp";
