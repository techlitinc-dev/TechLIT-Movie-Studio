import manifest from "./option-thumbnails.json";

export interface OptionThumbnail {
  slug: string;
  label: string;
  description: string;
}

export type OptionCategory = keyof typeof manifest;

export const optionManifest = manifest as Record<OptionCategory, readonly OptionThumbnail[]>;

export function optionItems(category: OptionCategory): readonly OptionThumbnail[] {
  return optionManifest[category] ?? [];
}

export function optionImage(category: OptionCategory, slug: string): string {
  return `/options/${category}/${slug}.webp`;
}

export function optionLabel(category: OptionCategory, slug: string): string {
  return optionItems(category).find((item) => item.slug === slug)?.label ?? "Auto";
}
