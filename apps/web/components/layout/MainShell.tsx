"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { useState } from "react";
import { Badge, BudgetMeter, Button, CloudModeBadge, Popover } from "@techlit/ui";
import { StudioSwitcher } from "@/components/layout/StudioSwitcher";
import { StudioIcon } from "@/components/studio/StudioIcon";
import { mainNavigation } from "@/lib/studio-mock";

export function MainShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const [profileOpen, setProfileOpen] = useState(false);
  const [studioSwitcherOpen, setStudioSwitcherOpen] = useState(false);

  return (
    <div className="techlit-ui techlit-main-shell">
      <header className="techlit-main-header">
        <button
          aria-haspopup="dialog"
          className="techlit-brand techlit-brand-trigger"
          onClick={() => setStudioSwitcherOpen(true)}
          type="button"
        >
          <span className="techlit-brand-mark" aria-hidden="true">
            TL
          </span>
          <span>TechLIT Studio</span>
          <StudioIcon name="chevron-down" size={14} />
        </button>
        <nav aria-label="Primary" className="techlit-main-nav">
          {mainNavigation.map((item) => (
            <Link aria-current={pathname === item.href ? "page" : undefined} href={item.href} key={item.href}>
              {item.label}
            </Link>
          ))}
        </nav>
        <div className="techlit-main-header__spacer" />
        <div className="techlit-main-header__utilities">
          <Badge tone="accent">Foundation 01</Badge>
          <BudgetMeter detail="72% left" label="Project budget" usedPercent={28} />
          <CloudModeBadge mode="local" />
          <Link href="/assets">
            <Button variant="ghost">Assets</Button>
          </Link>
          <Link href="/settings/ops">
            <Button variant="ghost">Ops</Button>
          </Link>
          <span style={{ position: "relative" }}>
            <Button
              aria-expanded={profileOpen}
              aria-haspopup="dialog"
              onClick={() => setProfileOpen((open) => !open)}
              variant="ghost"
            >
              Dev Workspace
            </Button>
            <Popover label="Workspace profile" open={profileOpen}>
              <div className="techlit-menu">
                <strong style={{ padding: "8px 12px" }}>TechLIT workspace</strong>
                <Link href="/settings/cloud" onClick={() => setProfileOpen(false)}>
                  Providers
                </Link>
                <Link href="/settings/cloud" onClick={() => setProfileOpen(false)}>
                  Usage
                </Link>
                <Link href="/settings/cloud" onClick={() => setProfileOpen(false)}>
                  Audit log
                </Link>
              </div>
            </Popover>
          </span>
        </div>
      </header>
      {children}
      <StudioSwitcher onClose={() => setStudioSwitcherOpen(false)} open={studioSwitcherOpen} />
    </div>
  );
}
