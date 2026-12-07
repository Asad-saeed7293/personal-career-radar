"use client";

import { FormEvent, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { Button } from "@/components/ui/button";
import { apiGet, apiPatch, apiPost } from "@/lib/api-client";

interface AdminUser {
  id: number;
  email: string;
  display_name: string;
  role: "admin" | "user";
  is_active: boolean;
  created_at: string;
  last_login_at: string | null;
}

interface AdminOverview {
  users: { total: number; active: number; disabled: number };
  recent_sign_ins: { email: string; display_name: string; occurred_at: string }[];
  research_sources: { source: string; status: string; last_run_at: string; items_new: number }[];
  recent_source_failures: { source: string; occurred_at: string; error: string | null }[];
}

export default function AdminPage() {
  const queryClient = useQueryClient();
  const [form, setForm] = useState({ email: "", display_name: "", role: "user" as "admin" | "user" });
  const [resetToken, setResetToken] = useState("");
  const [error, setError] = useState("");
  const overview = useQuery({ queryKey: ["admin", "overview"], queryFn: () => apiGet<AdminOverview>("/admin/overview") });
  const users = useQuery({ queryKey: ["admin", "users"], queryFn: () => apiGet<AdminUser[]>("/admin/users") });
  const refresh = () => {
    void queryClient.invalidateQueries({ queryKey: ["admin"] });
  };
  const createUser = useMutation({
    mutationFn: (body: typeof form) => apiPost<{ user: AdminUser; reset_token: string }>("/admin/users", body),
    onSuccess: (result) => {
      setResetToken(result.reset_token);
      setForm({ email: "", display_name: "", role: "user" });
      setError("");
      refresh();
    },
    onError: (reason) => setError(reason instanceof Error ? reason.message : "Could not create account."),
  });
  const updateUser = useMutation({
    mutationFn: ({ id, body }: { id: number; body: Partial<Pick<AdminUser, "role" | "is_active">> }) =>
      apiPatch<AdminUser>(`/admin/users/${id}`, body),
    onSuccess: refresh,
    onError: (reason) => setError(reason instanceof Error ? reason.message : "Could not update account."),
  });
  const issueReset = useMutation({
    mutationFn: (id: number) => apiPost<{ reset_token: string }>(`/admin/users/${id}/password-reset`),
    onSuccess: (result) => {
      setResetToken(result.reset_token);
      setError("");
    },
    onError: (reason) => setError(reason instanceof Error ? reason.message : "Could not create reset token."),
  });

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError("");
    setResetToken("");
    createUser.mutate(form);
  }

  return (
    <div className="mx-auto flex max-w-6xl flex-col gap-6">
      <header>
        <p className="text-sm text-muted-foreground">System access and operations</p>
        <h1 className="mt-1 text-2xl font-semibold">Administration</h1>
      </header>

      {overview.isError && <ErrorMessage message="Could not load operations overview." retry={() => void overview.refetch()} />}
      {overview.data && (
        <>
          <section aria-label="Account totals" className="grid gap-3 sm:grid-cols-3">
            <Metric label="Users" value={overview.data.users.total} />
            <Metric label="Active" value={overview.data.users.active} />
            <Metric label="Disabled" value={overview.data.users.disabled} />
          </section>
          <section className="grid gap-4 lg:grid-cols-2">
            <section className="rounded-xl border bg-card p-4">
              <h2 className="font-semibold">Research service status</h2>
              <ul className="mt-3 flex flex-col gap-2 text-sm">
                {overview.data.research_sources.map((source) => (
                  <li key={source.source} className="flex justify-between gap-4 border-b pb-2 last:border-0">
                    <span>{source.source}</span>
                    <span className={source.status === "success" ? "text-muted-foreground" : "text-destructive"}>
                      {source.status} · {source.items_new} new
                    </span>
                  </li>
                ))}
              </ul>
            </section>
            <section className="rounded-xl border bg-card p-4">
              <h2 className="font-semibold">Recent sign-ins</h2>
              {overview.data.recent_sign_ins.length ? (
                <ul className="mt-3 flex flex-col gap-2 text-sm">
                  {overview.data.recent_sign_ins.map((signIn, index) => (
                    <li key={`${signIn.email}-${signIn.occurred_at}-${index}`} className="flex justify-between gap-4 border-b pb-2 last:border-0">
                      <span>{signIn.display_name} <span className="text-muted-foreground">({signIn.email})</span></span>
                      <time className="shrink-0 text-muted-foreground">{new Date(signIn.occurred_at).toLocaleString()}</time>
                    </li>
                  ))}
                </ul>
              ) : <p className="mt-3 text-sm text-muted-foreground">No sign-ins recorded yet.</p>}
            </section>
          </section>
          <section className="rounded-xl border bg-card p-4">
            <h2 className="font-semibold">Recent research failures</h2>
            {overview.data.recent_source_failures.length ? (
              <ul className="mt-3 flex flex-col gap-2 text-sm">
                {overview.data.recent_source_failures.map((failure, index) => (
                  <li key={`${failure.source}-${failure.occurred_at}-${index}`} className="border-b pb-2 last:border-0">
                    <span className="font-medium">{failure.source}</span> · {failure.error ?? "No error detail"}
                  </li>
                ))}
              </ul>
            ) : <p className="mt-3 text-sm text-muted-foreground">No recorded source failures.</p>}
          </section>
        </>
      )}

      <section className="rounded-xl border bg-card p-4">
        <h2 className="font-semibold">Create an account</h2>
        <p className="mt-1 text-sm text-muted-foreground">A single-use password setup token is shown once after account creation.</p>
        <form onSubmit={submit} className="mt-4 grid gap-3 md:grid-cols-[1fr_1fr_160px_auto]">
          <input className="h-10 rounded-md border bg-background px-3 text-sm" aria-label="Name" placeholder="Name" autoComplete="off" required maxLength={128} value={form.display_name} onChange={(event) => setForm({ ...form, display_name: event.target.value })} />
          <input className="h-10 rounded-md border bg-background px-3 text-sm" aria-label="Email" placeholder="Email" type="email" required value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} />
          <select className="h-10 rounded-md border bg-background px-3 text-sm" aria-label="New account role" value={form.role} onChange={(event) => setForm({ ...form, role: event.target.value as "admin" | "user" })}>
            <option value="user">User</option><option value="admin">Admin</option>
          </select>
          <Button type="submit" disabled={createUser.isPending}>{createUser.isPending ? "Creating..." : "Create user"}</Button>
        </form>
        {resetToken && (
          <div role="status" className="mt-4 rounded-lg border border-primary/30 bg-primary/5 p-3">
            <p className="text-sm font-medium">Copy this single-use reset token and share it securely with the account owner.</p>
            <code className="mt-2 block break-all text-xs">{resetToken}</code>
            <p className="mt-2 text-xs text-muted-foreground">They can enter it at <span className="font-mono">/reset-password</span>. It expires in 20 minutes.</p>
            <Button className="mt-2" variant="outline" size="sm" onClick={() => setResetToken("")}>Hide token</Button>
          </div>
        )}
        {error && <p role="alert" className="mt-3 text-sm text-destructive">{error}</p>}
      </section>

      <section className="rounded-xl border bg-card p-4">
        <h2 className="font-semibold">User accounts</h2>
        {users.isLoading ? <p className="mt-3 text-sm text-muted-foreground">Loading accounts...</p> : null}
        {users.isError && <ErrorMessage message="Could not load user accounts." retry={() => void users.refetch()} />}
        <div className="mt-3 overflow-x-auto">
          <table className="w-full min-w-[660px] text-left text-sm">
            <thead><tr className="border-b text-xs text-muted-foreground"><th className="p-2">Account</th><th className="p-2">Role</th><th className="p-2">Status</th><th className="p-2">Last sign-in</th><th className="p-2">Actions</th></tr></thead>
            <tbody>
              {(users.data ?? []).map((account) => (
                <tr key={account.id} className="border-b last:border-0">
                  <td className="p-2"><div className="font-medium">{account.display_name}</div><div className="text-xs text-muted-foreground">{account.email}</div></td>
                  <td className="p-2">
                    <select aria-label={`Role for ${account.email}`} className="h-8 rounded-md border bg-background px-2" value={account.role} onChange={(event) => updateUser.mutate({ id: account.id, body: { role: event.target.value as "admin" | "user" } })}>
                      <option value="user">User</option><option value="admin">Admin</option>
                    </select>
                  </td>
                  <td className="p-2">{account.is_active ? "Active" : "Disabled"}</td>
                  <td className="p-2 text-muted-foreground">{account.last_login_at ? new Date(account.last_login_at).toLocaleString() : "Never"}</td>
                  <td className="p-2"><div className="flex flex-wrap gap-2">
                    <Button size="sm" variant="outline" disabled={updateUser.isPending} onClick={() => updateUser.mutate({ id: account.id, body: { is_active: !account.is_active } })}>{account.is_active ? "Disable" : "Enable"}</Button>
                    <Button size="sm" variant="outline" disabled={!account.is_active || issueReset.isPending} onClick={() => issueReset.mutate(account.id)}>Reset access</Button>
                  </div></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </div>
  );
}

function Metric({ label, value }: { label: string; value: number }) {
  return <div className="rounded-xl border bg-card p-4"><p className="text-sm text-muted-foreground">{label}</p><p className="mt-1 text-2xl font-semibold">{value}</p></div>;
}

function ErrorMessage({ message, retry }: { message: string; retry: () => void }) {
  return <div role="alert" className="mt-3 flex items-center gap-3 text-sm text-destructive"><span>{message}</span><Button size="sm" variant="outline" onClick={retry}>Retry</Button></div>;
}
