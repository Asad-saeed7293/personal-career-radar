"use client";

import { MissionBoard } from "@/components/missions/mission-board";
import { MissionForm } from "@/components/missions/mission-form";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useMissions } from "@/hooks/use-missions";

export default function MissionsPage() {
  const { data: missions, isLoading, isError, refetch, isFetching } = useMissions();

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">Learning tasks</h1>
        <MissionForm />
      </div>

      {isLoading && <Skeleton className="h-48 w-full" />}
      {isError && (
        <p role="alert" className="flex items-center gap-3 text-sm text-destructive">
          Could not load missions.
          <Button size="sm" variant="outline" disabled={isFetching} onClick={() => refetch()}>
            {isFetching ? "Retrying..." : "Retry"}
          </Button>
        </p>
      )}
      {missions && <MissionBoard missions={missions} />}
    </div>
  );
}
