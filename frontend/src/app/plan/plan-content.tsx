"use client";

import { MissionBoard } from "@/components/missions/mission-board";
import { MissionForm } from "@/components/missions/mission-form";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useMissions } from "@/hooks/use-missions";

export default function PlanContent() {
  const { data: missions, isLoading, isError, refetch, isFetching } = useMissions();

  return (
    <div className="flex flex-col gap-6">
      <header className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-2xl font-semibold">My Plan</h1>
          <p className="mt-1 text-sm text-muted-foreground">
            Turn a career-relevant article, release, or repository into an editable task with a source and evidence.
          </p>
        </div>
        <MissionForm />
      </header>
      {isLoading && <Skeleton className="h-48 w-full" />}
      {isError && (
        <div role="alert" className="flex items-center gap-3 text-sm text-destructive">
          <span>Could not load your plan.</span>
          <Button size="sm" variant="outline" disabled={isFetching} onClick={() => refetch()}>
            {isFetching ? "Retrying..." : "Retry"}
          </Button>
        </div>
      )}
      {missions && <MissionBoard missions={missions} />}
    </div>
  );
}
