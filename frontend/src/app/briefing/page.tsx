"use client";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useGenerateBriefing, useLatestBriefing } from "@/hooks/use-briefing";

export default function BriefingPage() {
  const { data: briefing, isLoading, isError } = useLatestBriefing();
  const generate = useGenerateBriefing();

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">Daily Briefing</h1>
        <Button onClick={() => generate.mutate()} disabled={generate.isPending}>
          {generate.isPending ? "Generating..." : "Generate today's briefing"}
        </Button>
      </div>

      {isLoading && <Skeleton className="h-48 w-full" />}

      {isError && !briefing && (
        <p className="text-sm text-muted-foreground">
          No briefing yet — click &quot;Generate today&apos;s briefing&quot; to create one from your current
          discoveries.
        </p>
      )}

      {briefing && (
        <div className="flex flex-col gap-4">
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
                    <li key={item}>{item}</li>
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
                    <li key={item}>{item}</li>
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
                    <li key={item}>{item}</li>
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

          {!briefing.llm_used && (
            <p className="text-xs text-muted-foreground">
              Generated using deterministic templates (no LLM configured).
            </p>
          )}
        </div>
      )}
    </div>
  );
}
