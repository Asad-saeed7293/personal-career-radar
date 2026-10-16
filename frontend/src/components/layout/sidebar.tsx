"use client";

import {
  BarChart3,
  FolderGit2,
  History,
  LayoutDashboard,
  Menu,
  Newspaper,
  Settings as SettingsIcon,
  Sparkles,
  Target,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

import { ThemeToggle } from "@/components/layout/theme-toggle";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { href: "/", label: "Overview", icon: LayoutDashboard },
  { href: "/briefing", label: "Daily Briefing", icon: Sparkles },
  { href: "/discoveries", label: "Discoveries", icon: Newspaper },
  { href: "/missions", label: "Missions", icon: Target },
  { href: "/skills", label: "Skills & Roadmap", icon: BarChart3 },
  { href: "/projects", label: "Projects", icon: FolderGit2 },
  { href: "/history", label: "History", icon: History },
  { href: "/settings", label: "Settings", icon: SettingsIcon },
];

function NavLinks({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();

  return (
    <nav className="flex flex-col gap-1 px-2">
      {NAV_ITEMS.map(({ href, label, icon: Icon }) => {
        const active = href === "/" ? pathname === "/" : pathname?.startsWith(href);
        return (
          <Link
            key={href}
            href={href}
            onClick={onNavigate}
            className={cn(
              "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
              active
                ? "bg-primary/10 text-primary"
                : "text-muted-foreground hover:bg-muted hover:text-foreground",
            )}
          >
            <Icon className="size-4" />
            {label}
          </Link>
        );
      })}
    </nav>
  );
}

export function Sidebar() {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <>
      <header className="flex items-center justify-between border-b px-4 py-3 md:hidden">
        <span className="text-sm font-semibold">AI Learning Engine</span>
        <div className="flex items-center gap-1">
          <ThemeToggle />
          <button
            type="button"
            aria-label="Toggle navigation"
            className="rounded-md p-2 hover:bg-muted"
            onClick={() => setMobileOpen((open) => !open)}
          >
            {mobileOpen ? <X className="size-5" /> : <Menu className="size-5" />}
          </button>
        </div>
      </header>

      {mobileOpen && (
        <div className="border-b pb-3 md:hidden">
          <NavLinks onNavigate={() => setMobileOpen(false)} />
        </div>
      )}

      <aside className="hidden w-64 shrink-0 flex-col border-r md:flex">
        <div className="flex items-center justify-between px-4 py-4">
          <span className="text-sm font-semibold">AI Learning Engine</span>
          <ThemeToggle />
        </div>
        <NavLinks />
      </aside>
    </>
  );
}
