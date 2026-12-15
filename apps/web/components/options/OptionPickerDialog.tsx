"use client";

import { Dialog, OptionCard, OptionGrid } from "@techlit/ui";
import { optionImage, optionItems, type OptionCategory } from "@/lib/option-thumbnails";

interface OptionPickerDialogProps {
  open: boolean;
  title: string;
  category: OptionCategory;
  value: string;
  onClose: () => void;
  onSelect: (slug: string) => void;
}

export function OptionPickerDialog({
  open,
  title,
  category,
  value,
  onClose,
  onSelect
}: OptionPickerDialogProps) {
  return (
    <Dialog onClose={onClose} open={open} title={title}>
      <OptionGrid>
        {optionItems(category).map((item) => (
          <OptionCard
            description={item.description}
            imageSrc={optionImage(category, item.slug)}
            key={item.slug}
            onSelect={() => {
              onSelect(item.slug);
              onClose();
            }}
            selected={value === item.slug}
            title={item.label}
          />
        ))}
      </OptionGrid>
    </Dialog>
  );
}
