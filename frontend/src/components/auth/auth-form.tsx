"use client";

import { FormEvent, useState } from "react";
import Link from "next/link";

import { useAuth, type AuthUser } from "@/components/auth/auth-provider";
import { Button } from "@/components/ui/button";
import { apiPost } from "@/lib/api-client";

type AuthPayload = { user: AuthUser; csrf_token: string };

export function LoginForm() {
  const { acceptUser } = useAuth();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const result = await apiPost<AuthPayload>("/auth/login", { email, password });
      acceptUser(result.user);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Sign-in failed. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthCard title="Welcome back" description="Sign in to continue to your career radar.">
      <form onSubmit={submit} className="flex flex-col gap-4">
        <label className="flex flex-col gap-1.5 text-sm">
          Email
          <input className="h-10 rounded-md border bg-background px-3" type="email" autoComplete="username" required value={email} onChange={(event) => setEmail(event.target.value)} />
        </label>
        <label className="flex flex-col gap-1.5 text-sm">
          Password
          <input className="h-10 rounded-md border bg-background px-3" type="password" autoComplete="current-password" required value={password} onChange={(event) => setPassword(event.target.value)} />
        </label>
        {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
        <Button type="submit" disabled={busy}>{busy ? "Signing in..." : "Sign in"}</Button>
        <Link href="/reset-password" className="text-center text-sm text-muted-foreground underline">Have a password reset token?</Link>
      </form>
    </AuthCard>
  );
}

export function SetupForm() {
  const { acceptUser } = useAuth();
  const [form, setForm] = useState({ setup_token: "", email: "", display_name: "", password: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const result = await apiPost<AuthPayload>("/auth/setup", form);
      acceptUser(result.user);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Account setup failed. Check the token and try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthCard title="Create the administrator account" description="This one-time setup claims the existing project data for your administrator account.">
      <form onSubmit={submit} className="flex flex-col gap-4">
        <label className="flex flex-col gap-1.5 text-sm">
          Setup token from backend\.env
          <input className="h-10 rounded-md border bg-background px-3" type="password" autoComplete="off" required minLength={32} value={form.setup_token} onChange={(event) => setForm({ ...form, setup_token: event.target.value })} />
        </label>
        <label className="flex flex-col gap-1.5 text-sm">
          Name
          <input className="h-10 rounded-md border bg-background px-3" autoComplete="name" required maxLength={128} value={form.display_name} onChange={(event) => setForm({ ...form, display_name: event.target.value })} />
        </label>
        <label className="flex flex-col gap-1.5 text-sm">
          Email
          <input className="h-10 rounded-md border bg-background px-3" type="email" autoComplete="email" required value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} />
        </label>
        <label className="flex flex-col gap-1.5 text-sm">
          Password (at least 12 characters)
          <input className="h-10 rounded-md border bg-background px-3" type="password" autoComplete="new-password" minLength={12} maxLength={256} required value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} />
        </label>
        {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
        <Button type="submit" disabled={busy}>{busy ? "Creating account..." : "Secure setup and continue"}</Button>
      </form>
    </AuthCard>
  );
}

export function ResetPasswordForm({ initialToken = "" }: { initialToken?: string }) {
  const [token, setToken] = useState(initialToken);
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [done, setDone] = useState(false);
  const [busy, setBusy] = useState(false);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      await apiPost("/auth/password-reset", { token, new_password: password });
      setDone(true);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Password reset failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthCard title="Set a new password" description="Reset tokens are single-use and expire after 20 minutes.">
      {done ? (
        <p role="status" className="text-sm">Password updated. <Link className="underline" href="/login">Sign in</Link>.</p>
      ) : (
        <form onSubmit={submit} className="flex flex-col gap-4">
          <label className="flex flex-col gap-1.5 text-sm">
            Reset token
            <input className="h-10 rounded-md border bg-background px-3" type="password" autoComplete="off" minLength={32} required value={token} onChange={(event) => setToken(event.target.value)} />
          </label>
          <label className="flex flex-col gap-1.5 text-sm">
            New password (at least 12 characters)
            <input className="h-10 rounded-md border bg-background px-3" type="password" autoComplete="new-password" minLength={12} maxLength={256} required value={password} onChange={(event) => setPassword(event.target.value)} />
          </label>
          {error && <p role="alert" className="text-sm text-destructive">{error}</p>}
          <Button type="submit" disabled={busy}>{busy ? "Updating..." : "Set password"}</Button>
        </form>
      )}
    </AuthCard>
  );
}

function AuthCard({ title, description, children }: { title: string; description: string; children: React.ReactNode }) {
  return (
    <div className="grid min-h-[80vh] place-items-center">
      <section className="w-full max-w-md rounded-xl border bg-card p-6 shadow-sm">
        <Link href="/" className="text-sm font-semibold text-primary">Personal Career Radar</Link>
        <h1 className="mt-6 text-xl font-semibold tracking-tight">{title}</h1>
        <p className="mb-6 mt-2 text-sm text-muted-foreground">{description}</p>
        {children}
      </section>
    </div>
  );
}
