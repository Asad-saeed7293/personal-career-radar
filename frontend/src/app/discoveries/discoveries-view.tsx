"use client";

import { useState } from "react";

import { DiscoveryCard } from "@/components/discoveries/discovery-card";
import { DiscoveryFilters } from "@/components/discoveries/discovery-filters";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useDiscoveries, useRefreshDiscoveries } from "@/hooks/use-discoveries";
import { useSourceRuns } from "@/hooks/use-source-runs";
import { formatKarachi } from "@/lib/format";

const PAGE_SIZE = 20;

export default function DiscoveriesView({
  initialCategory = "",
  initialDomain,
}: {
  initialCategory?: string;
  initialDomain?: "bi" | "ai";
}) {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState(initialCategory);
  const [sort, setSort] = useState("date");
  const [sourceSlug, setSourceSlug] = useState("");
  const [minScore, setMinScore] = useState(0);
  const [bookmarkedOnly, setBookmarkedOnly] = useState(false);
  const [unreadOnly, setUnreadOnly] = useState(false);
  const [includeDismissed, setIncludeDismissed] = useState(false);
  const [page, setPage] = useState(1);
  const domain = initialDomain;

  const { data, isLoading, isError, refetch, isFetching } = useDiscoveries({
    search,
    category,
    sort,
    sourceSlug,
    domain,
    minScore,
    bookmarkedOnly,
    unreadOnly,
    includeDismissed,
    page,
    pageSize: PAGE_SIZE,
  });
  const refresh = useRefreshDiscoveries();
  const { data: sourceRuns } = useSourceRuns();

  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;
  const sources = Array.from(new Set((sourceRuns ?? []).flatMap((run) => (run.source_slug ? [run.source_slug] : [])))).sort();

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">
          {domain === "bi"
            ? "BI & Data"
            : domain === "ai"
              ? "AI & Automation"
              : category === "github_repo" || category === "github_resources"
                ? "GitHub & Tools"
                : category === "engineering_blog" || category === "content_resources"
                  ? "Blogs & Podcasts"
                  : "Career Radar"}
        </h1>
        <Button onClick={() => refresh.mutate()} disabled={refresh.isPending}>
          {refresh.isPending ? "Refreshing..." : "Refresh now"}
        </Button>
      </div>

      {sourceRuns && sourceRuns.length > 0 && (
        <section aria-label="Latest source refresh status" className="rounded-lg border p-4">
          <h2 className="mb-2 text-sm font-medium">
            Latest refresh: {formatKarachi(sourceRuns[0].started_at)}
          </h2>
          <ul className="flex flex-wrap gap-x-5 gap-y-2 text-xs">
            {Array.from(
              sourceRuns.reduce((latest, run) => {
                if (run.source_slug && !latest.has(run.source_slug)) latest.set(run.source_slug, run);
                return latest;
              }, new Map<string, (typeof sourceRuns)[number]>()),
            ).map(([slug, run]) => (
              <li key={slug} className={run.status === "success" ? "text-muted-foreground" : "text-destructive"}>
                {slug}: {run.status}, {run.items_new} new
                {run.error_message ? ` — ${run.error_message}` : ""}
              </li>
            ))}
          </ul>
        </section>
      )}

      {refresh.data && (
        <section role="status" className="rounded-lg border p-4 text-sm">
          <p>
            Refresh finished: {refresh.data.total_new} new discoveries from{" "}
            {refresh.data.runs.filter((run) => run.status === "success").length} of{" "}
            {refresh.data.runs.length} sources.
          </p>
          <ul className="mt-2 flex flex-col gap-1 text-xs">
            {refresh.data.runs.map((run) => (
              <li key={run.source_slug} className={run.status === "success" ? "text-muted-foreground" : "text-destructive"}>
                {run.source_slug}: {run.status}, {run.items_new} new
                {run.error_message ? ` — ${run.error_message}` : ""}
              </li>
            ))}
          </ul>
        </section>
      )}
      {refresh.isError && (
        <p role="alert" className="text-sm text-destructive">
          Refresh request failed: {refresh.error.message}. Check the backend and retry.
        </p>
      )}

      <DiscoveryFilters
        search={search}
        category={category}
        sort={sort}
        sourceSlug={sourceSlug}
        minScore={minScore}
        bookmarkedOnly={bookmarkedOnly}
        unreadOnly={unreadOnly}
        includeDismissed={includeDismissed}
        sources={sources}
        onSearchChange={(value) => {
          setSearch(value);
          setPage(1);
        }}
        onCategoryChange={(value) => {
          setCategory(value);
          setPage(1);
        }}
        onSortChange={(value) => {
          setSort(value);
          setPage(1);
        }}
        onSourceChange={(value) => {
          setSourceSlug(value);
          setPage(1);
        }}
        onMinScoreChange={(value) => {
          setMinScore(value);
          setPage(1);
        }}
        onBookmarkedChange={(value) => {
          setBookmarkedOnly(value);
          setPage(1);
        }}
        onUnreadChange={(value) => {
          setUnreadOnly(value);
          setPage(1);
        }}
        onIncludeDismissedChange={(value) => {
          setIncludeDismissed(value);
          setPage(1);
        }}
      />

      {isLoading && (
        <div className="grid gap-3">
          {Array.from({ length: 4 }).map((_, index) => (
            <Skeleton key={index} className="h-24 w-full" />
          ))}
        </div>
      )}

      {isError && (
        <div role="alert" className="flex flex-wrap items-center gap-3 text-sm text-destructive">
          <span>Could not load discoveries. Check that the backend is running.</span>
          <Button variant="outline" size="sm" onClick={() => refetch()} disabled={isFetching}>
            {isFetching ? "Retrying..." : "Retry"}
          </Button>
        </div>
      )}

      {!isLoading && !isError && data?.items.length === 0 && (
        <p className="text-sm text-muted-foreground">
          No discoveries yet — run a refresh to collect the latest AI developments.
        </p>
      )}

      {!isLoading && !isError && data && data.items.length > 0 && (
        <div className="grid gap-3">
          {data.items.map((discovery) => (
            <DiscoveryCard key={discovery.id} discovery={discovery} />
          ))}
        </div>
      )}

      {data && data.total > PAGE_SIZE && (
        <div className="flex items-center justify-between">
          <Button variant="outline" disabled={page <= 1} onClick={() => setPage((current) => current - 1)}>
            Previous
          </Button>
          <span className="text-sm text-muted-foreground">
            Page {page} of {totalPages}
          </span>
          <Button variant="outline" disabled={page >= totalPages} onClick={() => setPage((current) => current + 1)}>
            Next
          </Button>
        </div>
      )}
    </div>
  );
}
