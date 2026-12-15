"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { Badge, Dialog } from "@techlit/ui";
import { StudioIcon } from "@/components/studio/StudioIcon";
import { heroPlaceholder, mediaPlaceholder, projectPlaceholder } from "@/lib/placeholders";

interface StudioSwitcherProps {
  open: boolean;
  onClose: () => void;
}

export function StudioSwitcher({ open, onClose }: StudioSwitcherProps) {
  const pathname = usePathname();
  const projectSlug = pathname.match(/^\/p\/([^/]+)/)?.[1];
  const studios = [
    {
      id: "cinema",
      title: "Cinema Studio",
      href: "/studio",
      image: heroPlaceholder,
      badge: "Featured",
      active: pathname === "/studio" || (pathname.startsWith("/p/") && !pathname.endsWith("/canvas"))
    },
    {
      id: "image",
      title: "Image Studio",
      href: "/image",
      image: mediaPlaceholder("image"),
      active: pathname === "/image"
    },
    {
      id: "video",
      title: "Video Studio",
      href: "/video",
      image: mediaPlaceholder("video"),
      active: pathname === "/video"
    },
    {
      id: "audio",
      title: "Dialogue & Voice",
      href: "/audio",
      image: mediaPlaceholder("audio"),
      active: pathname === "/audio"
    },
    {
      id: "assets",
      title: "Assets Library",
      href: "/assets",
      image: projectPlaceholder,
      active: pathname === "/assets"
    },
    {
      id: "canvas",
      title: "Production Canvas",
      href: projectSlug ? `/p/${projectSlug}/canvas` : "/studio",
      image: "/options/camera_setup/modern_digital.webp",
      badge: "Workflow",
      active: pathname.endsWith("/canvas")
    }
  ];

  return (
    <Dialog onClose={onClose} open={open} title="Choose your studio">
      <div className="techlit-studio-switcher">
        <div className="techlit-studio-switcher__intro">
          <span>One creative platform, purpose-built workspaces.</span>
          <Badge tone="accent">TechLIT Studio</Badge>
        </div>
        <div className="techlit-studio-switcher__grid">
          {studios.map((studio) => (
            <Link
              aria-current={studio.active ? "page" : undefined}
              className="techlit-studio-switcher__card"
              href={studio.href}
              key={studio.id}
              onClick={onClose}
            >
              <div className="techlit-studio-switcher__visual">
                <img alt="" src={studio.image} />
                {studio.badge ? <Badge tone="accent">{studio.badge}</Badge> : null}
                <span className="techlit-studio-switcher__open">
                  <StudioIcon name="arrow-up-right" size={17} />
                </span>
              </div>
              <span className="techlit-studio-switcher__label">
                {studio.title}
                {studio.active ? <i aria-label="Current studio" /> : null}
              </span>
            </Link>
          ))}
        </div>
        <div className="techlit-studio-switcher__footer">
          <StudioIcon name="sparkles" size={15} />
          <span>Move between workspaces without losing your creative flow.</span>
        </div>
      </div>
    </Dialog>
  );
}
