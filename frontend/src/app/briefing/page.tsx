"use client";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useGenerateBriefing, useLatestBriefing } from "@/hooks/use-briefing";
import { useDiscoveries } from "@/hooks/use-discoveries";
import { formatKarachi } from "@/lib/format";

export default function BriefingPage() {
  const { data: briefing, isLoading, isError, refetch, isFetching } = useLatestBriefing();
  const { data: discoveryData } = useDiscoveries({ page: 1, pageSize: 50, sort: "score" });
  const generate = useGenerateBriefing();
  const sourcesByTitle = new Map((discoveryData?.items ?? []).map((item) => [item.title, item]));

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">Daily Briefing</h1>
        <Button onClick={() => generate.mutate(Boolean(briefing))} disabled={generate.isPending}>
          {generate.isPending ? "Generating..." : briefing ? "Regenerate from latest research" : "Generate today's briefing"}
        </Button>
      </div>

      {isLoading && <Skeleton className="h-48 w-full" />}

      {isError && !briefing && (
        <div role="alert" className="flex flex-wrap items-center gap-3 text-sm text-muted-foreground">
          <span>
            The latest briefing could not be loaded. Generate one from your current discoveries, or retry if the
            backend request failed.
          </span>
          <Button variant="outline" size="sm" onClick={() => refetch()} disabled={isFetching}>
            {isFetching ? "Retrying..." : "Retry"}
          </Button>
        </div>
      )}

      {briefing && (
        <div className="flex flex-col gap-4">
          <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-muted-foreground">
            <span>Updated {formatKarachi(briefing.generated_at)}</span>
            <span>{briefing.llm_used ? `AI analysis · ${briefing.generation_provider}` : "Deterministic analysis · no live AI"}</span>
          </div>
          <Card>
            <CardHeader>
              <CardTitle>Concept to study</CardTitle>
            </CardHeader>
            <CardContent>{briefing.concept_to_study}</CardContent>
          </Card>

          {briefing.model_releases.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Model releases</CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="list-disc pl-4 text-sm">
                  {briefing.model_releases.map((item) => (
                    <li key={item}>{sourcesByTitle.has(item) ? <a className="underline underline-offset-4" href={sourcesByTitle.get(item)?.url} target="_blank" rel="noreferrer">{item}</a> : item}</li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          )}

          {briefing.repos_to_explore.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Repos worth exploring</CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="list-disc pl-4 text-sm">
                  {briefing.repos_to_explore.map((item) => (
                    <li key={item}>{sourcesByTitle.has(item) ? <a className="underline underline-offset-4" href={sourcesByTitle.get(item)?.url} target="_blank" rel="noreferrer">{item}</a> : item}</li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          )}

          {briefing.papers.length > 0 && (
            <Card>
              <CardHeader>
                <CardTitle>Research papers</CardTitle>
              </CardHeader>
              <CardContent>
                <ul className="list-disc pl-4 text-sm">
                  {briefing.papers.map((item) => (
                    <li key={item}>{sourcesByTitle.has(item) ? <a className="underline underline-offset-4" href={sourcesByTitle.get(item)?.url} target="_blank" rel="noreferrer">{item}</a> : item}</li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          )}

          {briefing.recommended_resource && (
            <Card>
              <CardHeader>
                <CardTitle>Recommended resource</CardTitle>
              </CardHeader>
              <CardContent>
                <a
                  href={briefing.recommended_resource.url}
                  target="_blank"
                  rel="noreferrer"
                  className="underline"
                >
                  {briefing.recommended_resource.url}
                </a>
              </CardContent>
            </Card>
          )}

          {briefing.generation_provider !== "unknown" && (
            <p className="text-xs text-muted-foreground">
              {briefing.llm_used
                ? `Recommendations generated with ${briefing.generation_provider}; discovery facts are from the linked sources.`
                : "Recommendations generated using deterministic templates; discovery facts are from the linked sources."}
            </p>
          )}
        </div>
      )}
    </div>
  );
}
