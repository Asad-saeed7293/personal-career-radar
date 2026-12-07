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
import { usePathname, useSearchParams } from "next/navigation";
import { Suspense, useState } from "react";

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

function matchActive(
  href: string,
  pathname: string | null,
  params: { get(name: string): string | null },
): boolean {
  const [path, query = ""] = href.split("?");
  if (path === "/") return pathname === "/";
  const onPath = pathname === path || (pathname?.startsWith(`${path}/`) ?? false);
  if (!onPath) return false;
  if (!query) return true;
  // The link carries query params (e.g. ?domain=bi): every one must match the
  // current URL, so sibling links sharing /discoveries don't all light up.
  let matches = true;
  new URLSearchParams(query).forEach((value, key) => {
    if (params.get(key) !== value) matches = false;
  });
  return matches;
}

function NavItems({
  onNavigate,
  isActive,
}: {
  onNavigate?: () => void;
  isActive: (href: string) => boolean;
}) {
  const { user } = useAuth();
  const items =
    user?.role === "admin"
      ? [...NAV_ITEMS, { href: "/admin", label: "Administration", icon: SettingsIcon }]
      : NAV_ITEMS;

  return (
    <nav aria-label="Main navigation" className="flex flex-col gap-1 px-2">
      {items.map(({ href, label, icon: Icon }) => {
        const active = isActive(href);
        return (
          <Link
            key={href}
            href={href}
            onClick={onNavigate}
            aria-current={active ? "page" : undefined}
            className={cn(
              "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-all duration-300 ease-out",
              active
                ? "bg-primary/10 text-primary shadow-sm ring-1 ring-foreground/5"
                : "text-muted-foreground hover:translate-x-0.5 hover:bg-foreground/5 hover:text-foreground",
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

function NavItemsLive({ onNavigate }: { onNavigate?: () => void }) {
  const pathname = usePathname();
  const params = useSearchParams();
  return <NavItems onNavigate={onNavigate} isActive={(href) => matchActive(href, pathname, params)} />;
}

function NavLinks({ onNavigate }: { onNavigate?: () => void }) {
  return (
    <Suspense fallback={<NavItems onNavigate={onNavigate} isActive={() => false} />}>
      <NavItemsLive onNavigate={onNavigate} />
    </Suspense>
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
      <header className="glass-panel sticky top-0 z-30 flex items-center justify-between border-b border-[var(--glass-border)] px-4 py-3 md:hidden">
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

      <aside className="glass-panel sticky top-0 hidden h-dvh w-64 shrink-0 flex-col border-r border-[var(--glass-border)] md:flex">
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
