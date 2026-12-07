"use client";

import { useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useCheckAIProvider, useSettings, useUpdateSettings } from "@/hooks/use-settings";
import { useRefreshDiscoveries } from "@/hooks/use-discoveries";
import { useSourceRuns } from "@/hooks/use-source-runs";
import { formatKarachi } from "@/lib/format";
import { apiGet } from "@/lib/api-client";
import { useAuth } from "@/components/auth/auth-provider";
import type { AppSettings } from "@/lib/types";
import type { CareerInterest } from "@/lib/types";

const PROVIDERS: { value: AppSettings["provider"]; label: string }[] = [
  { value: "template", label: "Deterministic templates (no AI service)" },
  { value: "gemini", label: "Google Gemini API" },
  { value: "ollama", label: "Ollama (local)" },
  { value: "anthropic", label: "Anthropic API" },
  { value: "openai", label: "OpenAI API" },
  { value: "openai_compatible", label: "Other OpenAI-compatible API" },
];

const DEFAULT_MODELS: Record<AppSettings["provider"], string> = {
  template: "deterministic",
  gemini: "",
  ollama: "",
  anthropic: "",
  openai: "",
  openai_compatible: "",
};

function isAIProvider(value: string): value is AppSettings["provider"] {
  return PROVIDERS.some((provider) => provider.value === value);
}

export default function SettingsPage() {
  const { user } = useAuth();
  const { data: settings, isLoading, isError, refetch, isFetching } = useSettings();
  const updateSettings = useUpdateSettings();
  const checkProvider = useCheckAIProvider();
  const sourceRuns = useSourceRuns();
  const refreshSources = useRefreshDiscoveries();
  const [hourDraft, setHourDraft] = useState<number | null>(null);
  const [minuteDraft, setMinuteDraft] = useState<number | null>(null);
  const [providerDraft, setProviderDraft] = useState<AppSettings["provider"] | null>(null);
  const [modelDraft, setModelDraft] = useState<string | null>(null);
  const [endpointDraft, setEndpointDraft] = useState<string | null>(null);
  const [apiKeyDraft, setApiKeyDraft] = useState("");
  const [removeKeyDraft, setRemoveKeyDraft] = useState(false);
  const [models, setModels] = useState<string[] | null>(null);
  const [modelsError, setModelsError] = useState("");
  const [enabledSourcesDraft, setEnabledSourcesDraft] = useState<string[] | null>(null);
  const [careerInterestsDraft, setCareerInterestsDraft] = useState<CareerInterest[] | null>(null);
  const [dailyTimeDraft, setDailyTimeDraft] = useState<number | null>(null);
  const hour = hourDraft ?? settings?.scheduler_hour ?? 8;
  const minute = minuteDraft ?? settings?.scheduler_minute ?? 0;
  const provider = providerDraft ?? settings?.provider ?? "template";
  const model = modelDraft ?? settings?.model ?? DEFAULT_MODELS[provider];
  const endpoint = endpointDraft ?? settings?.endpoint ?? "http://127.0.0.1:11434";
  const enabledSources = enabledSourcesDraft ?? settings?.enabled_source_slugs ?? [];
  const careerInterests = careerInterestsDraft ?? settings?.career_interests ?? [];
  const dailyTime = dailyTimeDraft ?? settings?.daily_time_budget_minutes ?? 45;
  const latestSourceRuns = Array.from(
    (sourceRuns.data ?? []).reduce((latest, run) => {
      if (run.source_slug && !latest.has(run.source_slug)) latest.set(run.source_slug, run);
      return latest;
    }, new Map<string, NonNullable<typeof sourceRuns.data>[number]>()),
  );

  const chooseProvider = (next: AppSettings["provider"]) => {
    setProviderDraft(next);
    setModelDraft(next === "template" ? DEFAULT_MODELS[next] : "");
    setEndpointDraft(next === "ollama" ? "http://127.0.0.1:11434" : "");
    setModels(null);
    setModelsError("");
  };

  const saveProvider = () =>
    updateSettings.mutate({
      provider,
      ...(model.trim() ? { model: model.trim() } : {}),
      ...(endpoint.trim() && (provider === "ollama" || provider === "openai_compatible") ? { endpoint: endpoint.trim() } : {}),
      ...(apiKeyDraft.trim() ? { api_key: apiKeyDraft.trim() } : {}),
      ...(removeKeyDraft ? { remove_api_key: true } : {}),
    }, {
      onSuccess: () => {
        setApiKeyDraft("");
        setRemoveKeyDraft(false);
        if (!model.trim()) setModelDraft(null);
      },
    });

  const discoverModels = async () => {
    setModelsError("");
    try {
      const result = await apiGet<{ models: string[] }>("/settings/ai/models");
      setModels(result.models);
      if (!result.models.length) setModelsError("No models were returned by this provider.");
    } catch (reason) {
      setModels(null);
      setModelsError(reason instanceof Error ? reason.message : "Could not retrieve provider models.");
    }
  };

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">Settings</h1>

      {isLoading && <Skeleton className="h-48 w-full" />}
      {isError && (
        <div role="alert" className="flex flex-wrap items-center gap-3 text-sm text-destructive">
          <span>Could not load settings. Check that the backend is running.</span>
          <Button variant="outline" size="sm" onClick={() => refetch()} disabled={isFetching}>
            {isFetching ? "Retrying..." : "Retry"}
          </Button>
        </div>
      )}

      {settings && (
        <>
          <Card>
            <CardHeader>
              <CardTitle>Your career profile</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col gap-4 text-sm">
              <p className="max-w-3xl text-muted-foreground">
                Started from the experience and interests in your supplied background. Skill levels are deliberately
                left unassessed until you set them. These interests personalize discovery explanations and can be
                changed any time.
              </p>
              <div className="grid gap-3 md:grid-cols-2">
                {careerInterests.map((interest, index) => (
                  <div key={`${interest.name}-${index}`} className="grid grid-cols-[minmax(0,1fr)_9rem_5rem_auto] items-end gap-2">
                    <label className="flex min-w-0 flex-col gap-1">
                      Technology / domain
                      <Input
                        value={interest.name}
                        maxLength={64}
                        onChange={(event) => {
                          const next = [...careerInterests];
                          next[index] = { ...interest, name: event.target.value };
                          setCareerInterestsDraft(next);
                        }}
                      />
                    </label>
                    <label className="flex flex-col gap-1">
                      Self-rating
                      <select
                        aria-label={`Skill level for ${interest.name}`}
                        value={interest.level}
                        onChange={(event) => {
                          const next = [...careerInterests];
                          next[index] = { ...interest, level: event.target.value as CareerInterest["level"] };
                          setCareerInterestsDraft(next);
                        }}
                        className="h-9 rounded-md border border-input bg-background px-2"
                      >
                        <option value="not_assessed">Not assessed</option>
                        <option value="beginner">Beginner</option>
                        <option value="developing">Developing</option>
                        <option value="competent">Competent</option>
                        <option value="proficient">Proficient</option>
                      </select>
                    </label>
                    <label className="flex flex-col gap-1">
                      Priority
                      <select
                        aria-label={`Priority for ${interest.name}`}
                        value={interest.priority}
                        onChange={(event) => {
                          const next = [...careerInterests];
                          next[index] = { ...interest, priority: Number(event.target.value) };
                          setCareerInterestsDraft(next);
                        }}
                        className="h-9 rounded-md border border-input bg-background px-2"
                      >
                        {[1, 2, 3, 4, 5].map((priority) => (
                          <option key={priority} value={priority}>{priority}</option>
                        ))}
                      </select>
                    </label>
                    <Button
                      type="button"
                      aria-label={`Remove ${interest.name}`}
                      variant="ghost"
                      onClick={() => setCareerInterestsDraft(careerInterests.filter((_, itemIndex) => itemIndex !== index))}
                    >
                      Remove
                    </Button>
                  </div>
                ))}
              </div>
              <div className="flex flex-wrap items-end gap-3">
                <Button
                  variant="outline"
                  onClick={() =>
                    setCareerInterestsDraft([
                      ...careerInterests,
                      { name: "", level: "not_assessed", priority: 3 },
                    ])
                  }
                  disabled={careerInterests.length >= 30}
                >
                  Add interest
                </Button>
                <label className="flex flex-col gap-1">
                  Daily learning time (minutes)
                  <Input
                    type="number"
                    min={10}
                    max={480}
                    value={dailyTime}
                    onChange={(event) => setDailyTimeDraft(Number(event.target.value))}
                    className="w-36"
                  />
                </label>
                <Button
                  onClick={() =>
                    updateSettings.mutate({
                      career_interests: careerInterests,
                      daily_time_budget_minutes: dailyTime,
                    })
                  }
                  disabled={updateSettings.isPending}
                >
                  {updateSettings.isPending ? "Saving..." : "Save career profile"}
                </Button>
              </div>
              {updateSettings.isError && (
                <p role="alert" className="text-destructive">
                  Could not save career profile: {updateSettings.error.message}
                </p>
              )}
            </CardContent>
          </Card>

          {settings.provider !== "template" && !settings.llm_configured && (
            <Card>
              <CardHeader>
                <CardTitle>LLM not configured</CardTitle>
              </CardHeader>
              <CardContent className="text-sm text-muted-foreground">
                The selected {settings.provider} provider is not ready to generate content. Keep using deterministic
                templates, configure this account&apos;s key if required, and use Check provider for a safe
                connectivity/status message. API keys are never returned to this page.
              </CardContent>
            </Card>
          )}

          <Card>
            <CardHeader>
              <CardTitle>AI provider</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col gap-4 text-sm">
              <label className="flex max-w-xl flex-col gap-1">
                Provider
                <select
                  aria-label="AI provider"
                  value={provider}
                  onChange={(event) => {
                    if (isAIProvider(event.target.value)) chooseProvider(event.target.value);
                  }}
                  className="h-9 rounded-md border border-input bg-background px-2"
                >
                  {PROVIDERS.map((item) => (
                    <option key={item.value} value={item.value}>
                      {item.label}
                    </option>
                  ))}
                </select>
              </label>

              <label className="flex max-w-xl flex-col gap-1">
                Model
                <Input
                  value={model}
                  onChange={(event) => setModelDraft(event.target.value)}
                  placeholder={provider === "template" ? "deterministic" : "Save provider to discover available models"}
                  maxLength={128}
                />
              </label>

              {(provider === "ollama" || provider === "openai_compatible") && (
                <label className="flex max-w-xl flex-col gap-1">
                  {provider === "ollama" ? "Local Ollama endpoint" : "Provider API base URL"}
                  <Input
                    value={endpoint}
                    onChange={(event) => setEndpointDraft(event.target.value)}
                    placeholder={provider === "ollama" ? "http://127.0.0.1:11434" : "https://api.example.com/v1"}
                  />
                </label>
              )}

              {provider !== "template" && provider !== "ollama" && (
                <label className="flex max-w-xl flex-col gap-1">
                  API key (stored encrypted for this account)
                  <Input
                    type="password"
                    autoComplete="new-password"
                    value={apiKeyDraft}
                    onChange={(event) => {
                      setApiKeyDraft(event.target.value);
                      setRemoveKeyDraft(false);
                    }}
                    placeholder={settings.provider === provider && settings.account_key_configured ? "Key saved; enter a new key to replace it" : "Enter API key"}
                    maxLength={4096}
                  />
                </label>
              )}

              {provider === "gemini" && (
                <p className="max-w-2xl text-muted-foreground">
                  Model availability, free-tier eligibility and request limits depend on Google AI
                  Studio, account, model availability, and current quota. This app does not enable billing. Check
                  Google&apos;s current{" "}
                  <a className="underline" href="https://ai.google.dev/gemini-api/docs/pricing" target="_blank" rel="noreferrer">
                    pricing and free-tier terms
                  </a>
                  .
                </p>
              )}

              <div className="flex flex-wrap gap-2">
                <Button onClick={saveProvider} disabled={updateSettings.isPending}>
                  {updateSettings.isPending ? "Saving..." : "Save AI settings"}
                </Button>
                {provider !== "template" && provider !== "ollama" && settings.provider === provider && settings.account_key_configured && (
                  <Button
                    variant="outline"
                    onClick={() => {
                      setApiKeyDraft("");
                      setRemoveKeyDraft(true);
                    }}
                  >
                    Remove saved key
                  </Button>
                )}
                <Button
                  variant="outline"
                  onClick={() => checkProvider.mutate()}
                  disabled={checkProvider.isPending || updateSettings.isPending}
                >
                  {checkProvider.isPending ? "Checking..." : "Check provider"}
                </Button>
                <Button variant="outline" onClick={() => void discoverModels()} disabled={updateSettings.isPending}>
                  Discover models
                </Button>
              </div>
              {removeKeyDraft && <p role="status" className="text-muted-foreground">The saved key will be removed when you save AI settings.</p>}
              {models && models.length > 0 && (
                <label className="flex max-w-xl flex-col gap-1">
                  Available models
                  <select
                    className="h-9 rounded-md border border-input bg-background px-2"
                    value=""
                    onChange={(event) => {
                      if (event.target.value) setModelDraft(event.target.value);
                    }}
                  >
                    <option value="">Choose a model to copy into Model</option>
                    {models.map((modelName) => <option key={modelName} value={modelName}>{modelName}</option>)}
                  </select>
                </label>
              )}
              {modelsError && <p role="alert" className="text-destructive">{modelsError}</p>}

              {updateSettings.isError && (
                <p role="alert" className="text-destructive">
                  Could not save AI settings: {updateSettings.error.message}
                </p>
              )}
              {updateSettings.isSuccess && <p role="status">Settings saved.</p>}
              {checkProvider.data && (
                <p
                  role={checkProvider.data.healthy ? "status" : "alert"}
                  className={checkProvider.data.healthy ? "text-muted-foreground" : "text-destructive"}
                >
                  {checkProvider.data.message}
                </p>
              )}
              {checkProvider.isError && (
                <p role="alert" className="text-destructive">
                  Provider health check failed: {checkProvider.error.message}
                </p>
              )}

              {provider !== "template" && (
                <p className="text-xs text-muted-foreground">
                  Save the provider, endpoint, and any new key before checking health or discovering models.
                </p>
              )}

              <div className="rounded-md border p-3">
                <p className="font-medium">API key handling</p>
                {provider === "gemini" || provider === "openai" || provider === "anthropic" || provider === "openai_compatible" ? (
                  <p className="mt-1 text-muted-foreground">
                    {settings.provider === provider && settings.account_key_configured
                      ? "A key is saved encrypted for this account. It is never sent back to the browser."
                      : settings.provider === provider && settings.key_configured
                        ? "A backend environment key is configured; it is never sent to the browser."
                        : "No key is configured for this account. Enter one above; it will be encrypted by the backend."}
                  </p>
                ) : (
                  <p className="mt-1 text-muted-foreground">
                    {provider === "ollama" ? "Ollama uses the local service; no API key is sent." : "No API key is used."}
                  </p>
                )}
              </div>
            </CardContent>
          </Card>

          {user?.role === "admin" ? <Card>
            <CardHeader>
              <CardTitle>Daily schedule ({settings.timezone})</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-wrap items-end gap-3">
              <label className="flex flex-col gap-1 text-sm">
                Hour
                <Input
                  type="number"
                  min={0}
                  max={23}
                  value={hour}
                  onChange={(event) => setHourDraft(Number(event.target.value))}
                  className="w-24"
                />
              </label>
              <label className="flex flex-col gap-1 text-sm">
                Minute
                <Input
                  type="number"
                  min={0}
                  max={59}
                  value={minute}
                  onChange={(event) => setMinuteDraft(Number(event.target.value))}
                  className="w-24"
                />
              </label>
              <Button
                onClick={() => updateSettings.mutate({ scheduler_hour: hour, scheduler_minute: minute })}
                disabled={updateSettings.isPending}
              >
                {updateSettings.isPending ? "Saving..." : "Save schedule"}
              </Button>
            </CardContent>
          </Card> : (
            <Card><CardHeader><CardTitle>Daily schedule</CardTitle></CardHeader><CardContent className="text-sm text-muted-foreground">The daily schedule is managed by an administrator.</CardContent></Card>
          )}

          {user?.role === "admin" ? <Card>
            <CardHeader>
              <CardTitle>Research sources</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col gap-4 text-sm">
              <p className="text-muted-foreground">Choose which public sources run when you refresh. A rate-limited source is isolated from the others.</p>
              <div className="grid gap-2 sm:grid-cols-2">
                {settings.available_source_slugs.map((slug) => (
                  <label key={slug} className="flex items-center gap-2 rounded-md border p-2">
                    <input
                      type="checkbox"
                      checked={enabledSources.includes(slug)}
                      onChange={(event) => {
                        const next = event.target.checked
                          ? [...enabledSources, slug]
                          : enabledSources.filter((enabled) => enabled !== slug);
                        setEnabledSourcesDraft(next);
                      }}
                    />
                    <span>{slug.replace(/_/g, " ")}</span>
                  </label>
                ))}
              </div>
              <div className="flex flex-wrap gap-2">
                <Button
                  variant="outline"
                  onClick={() => updateSettings.mutate({ enabled_source_slugs: enabledSources })}
                  disabled={updateSettings.isPending}
                >
                  {updateSettings.isPending ? "Saving..." : "Save source selection"}
                </Button>
                <Button onClick={() => refreshSources.mutate()} disabled={refreshSources.isPending}>
                  {refreshSources.isPending ? "Refreshing..." : "Refresh enabled sources"}
                </Button>
              </div>
              {refreshSources.data && (
                <p role="status">
                  Refresh stored {refreshSources.data.total_new} new items;{" "}
                  {refreshSources.data.runs.filter((run) => run.status === "success").length} of{" "}
                  {refreshSources.data.runs.length} enabled sources succeeded.
                </p>
              )}
              {refreshSources.isError && (
                <p role="alert" className="text-destructive">Source refresh failed: {refreshSources.error.message}</p>
              )}
              {sourceRuns.isLoading && <Skeleton className="h-20 w-full" />}
              {sourceRuns.isError && (
                <div className="flex items-center justify-between gap-2">
                  <p role="alert" className="text-destructive">Source health could not load.</p>
                  <Button variant="outline" size="sm" onClick={() => sourceRuns.refetch()}>Retry</Button>
                </div>
              )}
              {latestSourceRuns.length > 0 && (
                <ul className="divide-y rounded-md border">
                  {latestSourceRuns.map(([slug, run]) => (
                    <li key={slug} className="flex flex-wrap items-start justify-between gap-2 p-2">
                      <span className="font-medium">{slug.replace(/_/g, " ")}</span>
                      <span className={run.status === "success" ? "text-muted-foreground" : "text-destructive"}>
                        {run.status} · {run.items_new} new · {formatKarachi(run.started_at)}
                        {run.error_message ? ` — ${run.error_message}` : ""}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card> : (
            <Card><CardHeader><CardTitle>Research sources</CardTitle></CardHeader><CardContent className="text-sm text-muted-foreground">Research source selection is managed by an administrator.</CardContent></Card>
          )}
        </>
      )}
    </div>
  );
}
