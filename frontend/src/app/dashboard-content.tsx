"use client";

import Link from "next/link";
import { ArrowRight, BookOpenCheck, CircleDot, RefreshCw, Sparkles, Target } from "lucide-react";

import { DiscoveryCard } from "@/components/discoveries/discovery-card";
import { Badge } from "@/components/ui/badge";
import { Button, buttonVariants } from "@/components/ui/button";
import { Tilt } from "@/components/ui/tilt";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useDashboardMetrics } from "@/hooks/use-dashboard-metrics";
import { useLatestBriefing, useGenerateBriefing } from "@/hooks/use-briefing";
import { useDiscoveries, useRefreshDiscoveries } from "@/hooks/use-discoveries";
import { useMissions } from "@/hooks/use-missions";
import { useSourceRuns } from "@/hooks/use-source-runs";
import { useSettings } from "@/hooks/use-settings";
import { formatKarachi } from "@/lib/format";
import type { Discovery, Mission, SourceRun } from "@/lib/types";

function MissionProgress({ mission }: { mission: Mission }) {
  const done = mission.acceptance_criteria.filter((criterion) => criterion.is_met).length;
  const total = mission.acceptance_criteria.length;
  const progress = total > 0 ? Math.round((done / total) * 100) : 0;

  return (
    <div className="mt-4 flex flex-col gap-2">
      <div className="flex items-center justify-between text-xs text-muted-foreground">
        <span>{total ? `${done} of ${total} acceptance checks` : "Mission in progress"}</span>
        {total > 0 && <span>{progress}%</span>}
      </div>
      {total > 0 && (
        <div
          role="progressbar"
          aria-label="Mission acceptance criteria progress"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={progress}
          className="h-1.5 overflow-hidden rounded-full bg-muted"
        >
          <div className="h-full rounded-full bg-primary transition-[width]" style={{ width: `${progress}%` }} />
        </div>
      )}
    </div>
  );
}

export default function DashboardPage() {
  const metrics = useDashboardMetrics();
  const discoveries = useDiscoveries({ page: 1, pageSize: 100, sort: "career" });
  const missions = useMissions();
  const briefing = useLatestBriefing();
  const sourceRuns = useSourceRuns();
  const generateBriefing = useGenerateBriefing();
  const refreshDiscoveries = useRefreshDiscoveries();
  const settings = useSettings();
  const dailyBudget = settings.data?.daily_time_budget_minutes ?? 45;
  const dailySelection = [...(discoveries.data?.items ?? [])]
    .filter((item) => (item.career_relevance_score ?? 0) > 0 && !item.is_stale && !item.is_dismissed)
    .sort((a, b) => (b.career_relevance_score ?? 0) - (a.career_relevance_score ?? 0))
    .reduce(
      (selection, item) => {
        const effort = item.estimated_learning_minutes ?? 15;
        if (selection.items.length >= 3 || selection.minutes + effort > dailyBudget) return selection;
        return { items: [...selection.items, item], minutes: selection.minutes + effort };
      },
      { items: [] as Discovery[], minutes: 0 },
    );
  const priorityDiscoveries = dailySelection.items;
  const scheduledMinutes = dailySelection.minutes;

  const activeMissions = (missions.data ?? [])
    .filter((mission) => ["in_progress", "ready", "inbox"].includes(mission.status))
    .sort((a, b) => b.priority - a.priority || a.deadline_at.localeCompare(b.deadline_at));
  const recentlyCompleted = (missions.data ?? [])
    .filter((mission) => mission.status === "completed")
    .sort((a, b) => b.created_at.localeCompare(a.created_at))
    .slice(0, 3);
  const currentMission = activeMissions[0];
  const latestBySource = Array.from(
    (sourceRuns.data ?? []).reduce((latest, run) => {
      if (run.source_slug && !latest.has(run.source_slug)) latest.set(run.source_slug, run);
      return latest;
    }, new Map<string, SourceRun>()),
  );
  const latestRefresh = sourceRuns.data?.[0];
  const openMissions = metrics.data
    ? Object.entries(metrics.data.missions_by_status)
        .filter(([status]) => status !== "completed" && status !== "skipped")
        .reduce((total, [, count]) => total + count, 0)
    : 0;
  const skillCount = metrics.data ? Object.values(metrics.data.skills_by_level).reduce((total, count) => total + count, 0) : 0;

  return (
    <div className="mx-auto flex w-full max-w-7xl flex-col gap-5">
      <header className="animate-rise flex flex-wrap items-end justify-between gap-4">
        <div className="space-y-2">
          <div className="flex items-center gap-2 text-xs font-medium uppercase tracking-[0.16em] text-primary">
            <Sparkles className="size-4" />
            Personalized career intelligence
          </div>
          <h1 className="text-3xl font-semibold tracking-tight">Today</h1>
          <p className="max-w-2xl text-sm text-muted-foreground">
            Recent changes across BI, data, cloud, developer tools, and AI—ranked against your interests and turned into practical learning tasks.
          </p>
          {settings.data && (
            <p className="text-xs text-muted-foreground">
              Daily learning time: {settings.data.daily_time_budget_minutes} minutes.{" "}
              <Link href="/settings" className="underline">Edit interests and priorities</Link>
            </p>
          )}
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="outline"
            onClick={() => refreshDiscoveries.mutate()}
            disabled={refreshDiscoveries.isPending}
          >
            <RefreshCw className={`mr-2 size-4 ${refreshDiscoveries.isPending ? "animate-spin" : ""}`} />
            {refreshDiscoveries.isPending ? "Refreshing sources..." : "Refresh research"}
          </Button>
          <Link href="/discoveries" className={buttonVariants()}>
            Open discovery feed <ArrowRight className="ml-2 size-4" />
          </Link>
        </div>
      </header>

      <section aria-label="Research and learning totals" className="animate-rise grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {metrics.isLoading ? (
          Array.from({ length: 4 }).map((_, index) => <Skeleton key={index} className="h-24 w-full rounded-xl" />)
        ) : metrics.isError ? (
          <Card className="sm:col-span-2 xl:col-span-4">
            <CardContent className="flex flex-wrap items-center justify-between gap-3 py-4 text-sm">
              <p role="alert" className="text-destructive">Dashboard totals could not load from the API.</p>
              <Button variant="outline" size="sm" onClick={() => metrics.refetch()} disabled={metrics.isFetching}>
                Retry
              </Button>
            </CardContent>
          </Card>
        ) : metrics.data ? (
          [
            { label: "Tracked discoveries", value: metrics.data.total_discoveries, note: "Collected and deduplicated" },
            { label: "New today", value: metrics.data.new_today, note: "First seen in your local day" },
            { label: "Open missions", value: openMissions, note: currentMission ? "One is ready to continue" : "Pick a source to learn from" },
            { label: "Skills practiced", value: skillCount, note: "Updated through completed work" },
          ].map((item) => (
            <Tilt key={item.label} max={10} lift={8}>
              <Card size="sm" className="h-full">
                <CardContent className="flex items-start justify-between gap-2 py-4">
                  <div>
                    <p className="text-xs font-medium text-muted-foreground">{item.label}</p>
                    <p className="mt-1 text-2xl font-semibold tabular-nums tracking-tight">{item.value}</p>
                    <p className="mt-1 text-[11px] text-muted-foreground">{item.note}</p>
                  </div>
                  <CircleDot aria-hidden="true" className="mt-1 size-4 text-primary/70" />
                </CardContent>
              </Card>
            </Tilt>
          ))
        ) : null}
      </section>

      {refreshDiscoveries.data && (
        <div role="status" className="rounded-lg border bg-muted/30 px-4 py-3 text-sm">
          Refresh stored {refreshDiscoveries.data.total_new} new discoveries.{" "}
          {refreshDiscoveries.data.runs.filter((run) => run.status === "success").length} of{" "}
          {refreshDiscoveries.data.runs.length} sources succeeded.
          <Link href="/discoveries" className="ml-2 underline underline-offset-4">View source status</Link>
        </div>
      )}
      {refreshDiscoveries.isError && (
        <p role="alert" className="text-sm text-destructive">
          Research refresh failed: {refreshDiscoveries.error.message}
        </p>
      )}

      <div className="grid items-start gap-5 xl:grid-cols-[minmax(0,1.7fr)_minmax(18rem,0.9fr)]">
        <div className="flex min-w-0 flex-col gap-6">
          <section className="space-y-3" aria-labelledby="priority-heading">
            <div className="flex items-end justify-between gap-3">
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">Signal over noise</p>
                <h2 id="priority-heading" className="mt-1 text-lg font-semibold tracking-tight">What matters to you</h2>
              </div>
              <Link className="text-sm text-primary hover:underline" href="/discoveries">All discoveries</Link>
            </div>
            {discoveries.isLoading && <Skeleton className="h-32 w-full rounded-xl" />}
            {discoveries.isError && (
              <div className="flex items-center justify-between rounded-lg border p-4 text-sm">
                <span role="alert" className="text-destructive">Could not load ranked discoveries.</span>
                <Button size="sm" variant="outline" onClick={() => discoveries.refetch()}>Retry</Button>
              </div>
            )}
            {discoveries.data?.items.length === 0 && (
              <Card><CardContent className="py-5 text-sm text-muted-foreground">No research items yet. Refresh your selected real sources to start the career feed.</CardContent></Card>
            )}
            {discoveries.data && discoveries.data.items.length > 0 && priorityDiscoveries.length === 0 && (
              <Card><CardContent className="py-5 text-sm text-muted-foreground">
                No recent items matched your saved career interests within today&apos;s {dailyBudget}-minute plan. Older and non-matching items remain available in the full radar.
              </CardContent></Card>
            )}
            {priorityDiscoveries.length > 0 && (
              <p className="text-xs text-muted-foreground">
                {priorityDiscoveries.length} actions · about {scheduledMinutes} of {dailyBudget} available minutes
              </p>
            )}
            <div className="flex flex-col gap-3">
              {priorityDiscoveries.map((discovery) => <DiscoveryCard key={discovery.id} discovery={discovery} />)}
            </div>
          </section>

          <section className="space-y-3" aria-labelledby="completed-heading">
            <div className="flex items-center justify-between gap-3">
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">Learning history</p>
                <h2 id="completed-heading" className="mt-1 text-lg font-semibold tracking-tight">Recently completed</h2>
              </div>
              <Link className="text-sm text-primary hover:underline" href="/history">Full history</Link>
            </div>
            {missions.isLoading ? <Skeleton className="h-16 w-full rounded-xl" /> : null}
            {missions.isError && <p role="alert" className="text-sm text-destructive">Mission history could not be loaded.</p>}
            {recentlyCompleted.length > 0 ? (
              <div className="divide-y rounded-xl border">
                {recentlyCompleted.map((mission) => (
                  <Link key={mission.id} href={`/missions/${mission.id}`} className="flex items-center justify-between gap-3 p-3 text-sm hover:bg-muted/40">
                    <span className="flex min-w-0 items-center gap-2 truncate"><BookOpenCheck className="size-4 shrink-0 text-primary" />{mission.title}</span>
                    <span className="shrink-0 text-xs text-muted-foreground">{mission.time_spent_minutes} min logged</span>
                  </Link>
                ))}
              </div>
            ) : !missions.isLoading && !missions.isError ? (
              <p className="rounded-xl border border-dashed p-4 text-sm text-muted-foreground">Completed missions will build your learning history and portfolio here.</p>
            ) : null}
          </section>
        </div>

        <aside className="flex flex-col gap-4">
          <Card className="border-primary/25 bg-primary/[0.035]">
            <CardHeader className="flex flex-row items-start justify-between gap-2">
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-primary">Your next step</p>
                <CardTitle className="mt-1 text-base">Learning mission</CardTitle>
              </div>
              <Target className="size-4 text-primary" />
            </CardHeader>
            <CardContent>
              {missions.isLoading ? <Skeleton className="h-20 w-full" /> : null}
              {missions.isError && (
                <div className="space-y-2 text-sm">
                  <p role="alert" className="text-destructive">Could not load missions.</p>
                  <Button size="sm" variant="outline" onClick={() => missions.refetch()}>Retry</Button>
                </div>
              )}
              {currentMission && (
                <>
                  <Link href={`/missions/${currentMission.id}`} className="font-medium leading-snug hover:underline">
                    {currentMission.title}
                  </Link>
                  <p className="mt-2 line-clamp-3 text-sm text-muted-foreground">{currentMission.objective}</p>
                  <MissionProgress mission={currentMission} />
                  <div className="mt-4 flex items-center justify-between gap-2">
                    <Badge variant={currentMission.status === "in_progress" ? "default" : "secondary"}>
                      {currentMission.status.replace(/_/g, " ")}
                    </Badge>
                    <span className="text-xs text-muted-foreground">Due {formatKarachi(currentMission.deadline_at)}</span>
                  </div>
                  <Link href={`/missions/${currentMission.id}`} className={buttonVariants({ variant: "outline", size: "sm", className: "mt-4 w-full" })}>
                    Continue mission
                  </Link>
                </>
              )}
              {!missions.isLoading && !missions.isError && !currentMission && (
                <div className="space-y-3">
                  <p className="text-sm text-muted-foreground">No active mission. Turn a high-signal discovery into a practical task.</p>
                  <Link href="/discoveries" className={buttonVariants({ size: "sm", className: "w-full" })}>
                    Choose a discovery
                  </Link>
                </div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between gap-2">
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">Briefing</p>
                <CardTitle className="mt-1 text-base">Daily direction</CardTitle>
              </div>
              <Sparkles className="size-4 text-primary" />
            </CardHeader>
            <CardContent>
              {briefing.isLoading ? <Skeleton className="h-16 w-full" /> : null}
              {briefing.isError && (
                <div className="space-y-3">
                  <p className="text-sm text-muted-foreground">No briefing is available for your collected research yet.</p>
                  <Button size="sm" variant="outline" onClick={() => generateBriefing.mutate(false)} disabled={generateBriefing.isPending}>
                    {generateBriefing.isPending ? "Generating..." : "Generate briefing"}
                  </Button>
                </div>
              )}
              {briefing.data && (
                <>
                  <p className="text-sm font-medium">{briefing.data.concept_to_study}</p>
                  <p className="mt-2 text-xs text-muted-foreground">
                    {briefing.data.llm_used
                      ? `AI recommendation (${briefing.data.generation_provider}); facts are from collected source items.`
                      : "Deterministic recommendation; no live AI was used."}
                  </p>
                  <Link href="/briefing" className={buttonVariants({ variant: "ghost", size: "sm", className: "mt-2 px-0" })}>
                    Read briefing <ArrowRight className="ml-2 size-4" />
                  </Link>
                </>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader className="flex flex-row items-center justify-between gap-3">
              <div>
                <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">Data freshness</p>
                <CardTitle className="mt-1 text-base">Research sources</CardTitle>
              </div>
              <Link href="/history" className={buttonVariants({ size: "sm", variant: "ghost" })}>Details</Link>
            </CardHeader>
            <CardContent>
              {sourceRuns.isLoading && <Skeleton className="h-20 w-full" />}
              {sourceRuns.isError && (
                <div className="space-y-2 text-sm">
                  <p role="alert" className="text-destructive">Source health is unavailable.</p>
                  <Button size="sm" variant="outline" onClick={() => sourceRuns.refetch()}>Retry</Button>
                </div>
              )}
              {sourceRuns.data && sourceRuns.data.length === 0 && (
                <p className="text-sm text-muted-foreground">No source refresh has run yet.</p>
              )}
              {latestRefresh && (
                <p className="mb-3 text-xs text-muted-foreground">Last attempt {formatKarachi(latestRefresh.started_at)}</p>
              )}
              {latestBySource.length > 0 && (
                <ul className="space-y-2">
                  {latestBySource.map(([slug, run]) => (
                    <li key={slug} className="flex items-start justify-between gap-3 text-xs">
                      <span className="min-w-0 truncate">{slug.replace(/_/g, " ")}</span>
                      <span className={run.status === "success" ? "shrink-0 text-emerald-600 dark:text-emerald-400" : "max-w-36 shrink-0 text-right text-destructive"}>
                        {run.status === "success" ? `${run.items_new} new` : `${run.status}: ${run.error_message ?? "unavailable"}`}
                      </span>
                    </li>
                  ))}
                </ul>
              )}
            </CardContent>
          </Card>
        </aside>
      </div>
    </div>
  );
}
