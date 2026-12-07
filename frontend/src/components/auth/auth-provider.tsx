"use client";

import { createContext, useCallback, useContext, useEffect, useMemo, useState } from "react";
import { usePathname, useRouter } from "next/navigation";

import { ApiError, apiGet, apiPost, clearAuthTokens } from "@/lib/api-client";

export interface AuthUser {
  id: number;
  email: string;
  display_name: string;
  role: "admin" | "user";
}

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  error: string | null;
  acceptUser: (user: AuthUser) => void;
  signOut: () => Promise<void>;
  retry: () => void;
}

const AuthContext = createContext<AuthContextValue | null>(null);
const AUTH_ROUTES = new Set(["/login", "/setup", "/reset-password"]);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [retryCount, setRetryCount] = useState(0);
  const isAuthRoute = AUTH_ROUTES.has(pathname);

  useEffect(() => {
    let cancelled = false;
    apiGet<{ user: AuthUser }>("/auth/me")
      .then((result) => {
        if (cancelled) return;
        setUser(result.user);
        if (isAuthRoute) router.replace("/");
        else if (pathname === "/admin" && result.user.role !== "admin") router.replace("/");
      })
      .catch(async (reason: unknown) => {
        if (cancelled) return;
        setUser(null);
        if (reason instanceof ApiError && reason.status === 401) {
          if (isAuthRoute) {
            if (pathname === "/setup") {
              try {
                const status = await apiGet<{ setup_required: boolean }>("/auth/setup-status");
                if (!status.setup_required && !cancelled) router.replace("/login");
              } catch {
                if (!cancelled) setError("Could not check account setup. Verify the backend is running.");
              }
            }
          } else {
            try {
              const status = await apiGet<{ setup_required: boolean }>("/auth/setup-status");
              if (!cancelled) router.replace(status.setup_required ? "/setup" : "/login");
            } catch {
              if (!cancelled) setError("Could not check sign-in status. Verify the backend is running.");
            }
          }
        } else if (!cancelled) {
          setError(reason instanceof Error ? reason.message : "Could not verify your account.");
        }
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, [isAuthRoute, pathname, retryCount, router]);

  const acceptUser = useCallback((nextUser: AuthUser) => {
    setUser(nextUser);
    setError(null);
    router.replace("/");
  }, [router]);

  const signOut = useCallback(async () => {
    await apiPost("/auth/logout");
    clearAuthTokens();
    setUser(null);
    router.replace("/login");
  }, [router]);

  const retry = useCallback(() => {
    setError(null);
    setLoading(true);
    setRetryCount((count) => count + 1);
  }, []);

  const value = useMemo(
    () => ({ user, loading, error, acceptUser, signOut, retry }),
    [user, loading, error, acceptUser, signOut, retry],
  );

  if (loading && !isAuthRoute) {
    return (
      <div className="grid min-h-screen place-items-center px-4 text-sm text-muted-foreground" role="status">
        Checking your session...
      </div>
    );
  }
  if (error && !isAuthRoute) {
    return (
      <div className="grid min-h-screen place-items-center px-4">
        <div className="max-w-md rounded-xl border bg-card p-6">
          <h1 className="font-semibold">Account service unavailable</h1>
          <p className="mt-2 text-sm text-muted-foreground">{error}</p>
          <button className="mt-4 rounded-md border px-3 py-2 text-sm" onClick={retry}>
            Retry
          </button>
        </div>
      </div>
    );
  }
  if (!isAuthRoute && !user) return null;

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const value = useContext(AuthContext);
  if (!value) throw new Error("useAuth must be used within AuthProvider.");
  return value;
}
