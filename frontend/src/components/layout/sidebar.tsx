"use client";

import {
  BarChart3,
  History,
  LayoutDashboard,
  Menu,
  Newspaper,
  Settings as SettingsIcon,
  Database,
  Bot,
  GitBranch,
  ListChecks,
  X,
} from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";

import { useAuth } from "@/components/auth/auth-provider";
import { ThemeToggle } from "@/components/layout/theme-toggle";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { href: "/", label: "Today", icon: LayoutDashboard },
  { href: "/discoveries?category=github_resources", label: "GitHub & Tools", icon: GitBranch },
  { href: "/discoveries?domain=bi", label: "BI & Data", icon: Database },
  { href: "/discoveries?domain=ai", label: "AI & Automation", icon: Bot },
  { href: "/discoveries?category=content_resources", label: "Blogs & Podcasts", icon: Newspaper },
  { href: "/plan", label: "My Plan", icon: ListChecks },
  { href: "/skills", label: "Skills & Projects", icon: BarChart3 },
  { href: "/history", label: "History", icon: History },
  { href: "/settings", label: "Settings", icon: SettingsIcon },
];

function NavLinks({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  const { user } = useAuth();
  const items = user?.role === "admin" ? [...NAV_ITEMS, { href: "/admin", label: "Administration", icon: SettingsIcon }] : NAV_ITEMS;

  return (
    <nav aria-label="Main navigation" className="flex flex-col gap-1 px-2">
      {items.map(({ href, label, icon: Icon }) => {
        const isActive = href === "/" ? pathname === "/" : Boolean(pathname?.startsWith(href.split("?")[0]));
        return (
          <Link
            key={href}
            href={href}
            onClick={onNavigate}
            aria-current={isActive ? "page" : undefined}
            className={cn(
              "flex items-center gap-3 rounded-md px-3 py-2 text-sm font-medium transition-colors",
              isActive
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
  const [signOutError, setSignOutError] = useState("");
  const pathname = usePathname();
  const { user, signOut } = useAuth();

  if (!user || ["/login", "/setup", "/reset-password"].includes(pathname)) return null;

  async function handleSignOut() {
    setSignOutError("");
    try {
      await signOut();
    } catch (reason) {
      setSignOutError(reason instanceof Error ? reason.message : "Could not sign out. Please retry.");
    }
  }

  return (
    <>
      <header className="flex items-center justify-between border-b px-4 py-3 md:hidden">
        <span className="text-sm font-semibold">Career Radar</span>
        <div className="flex items-center gap-1">
          <ThemeToggle />
          <button
            type="button"
            aria-label="Toggle navigation"
            aria-expanded={mobileOpen}
            aria-controls="mobile-navigation"
            className="rounded-md p-2 hover:bg-muted"
            onClick={() => setMobileOpen((open) => !open)}
          >
            {mobileOpen ? <X className="size-5" /> : <Menu className="size-5" />}
          </button>
        </div>
      </header>

      {mobileOpen && (
        <div id="mobile-navigation" className="border-b pb-3 md:hidden">
          <NavLinks onNavigate={() => setMobileOpen(false)} />
          <div className="mt-3 border-t px-5 pt-3">
            <p className="truncate text-sm font-medium">{user.display_name}</p>
            <p className="truncate text-xs text-muted-foreground">{user.email}</p>
            <button type="button" onClick={() => void handleSignOut()} className="mt-2 text-sm text-muted-foreground underline underline-offset-4 hover:text-foreground">
              Sign out
            </button>
            {signOutError && <p role="alert" className="mt-2 text-xs text-destructive">{signOutError}</p>}
          </div>
        </div>
      )}

      <aside className="hidden w-64 shrink-0 flex-col border-r md:flex">
        <div className="flex items-center justify-between px-4 py-4">
          <span className="text-sm font-semibold">Career Radar</span>
          <ThemeToggle />
        </div>
        <NavLinks />
        <div className="mt-auto border-t p-4">
          <p className="truncate text-sm font-medium">{user.display_name}</p>
          <p className="truncate text-xs text-muted-foreground">{user.email}</p>
          <button type="button" onClick={() => void handleSignOut()} className="mt-3 text-sm text-muted-foreground underline underline-offset-4 hover:text-foreground">
            Sign out
          </button>
          {signOutError && <p role="alert" className="mt-2 text-xs text-destructive">{signOutError}</p>}
        </div>
      </aside>
    </>
  );
}
