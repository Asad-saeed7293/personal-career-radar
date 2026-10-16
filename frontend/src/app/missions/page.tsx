"use client";

import { MissionBoard } from "@/components/missions/mission-board";
import { MissionForm } from "@/components/missions/mission-form";
import { Skeleton } from "@/components/ui/skeleton";
import { useMissions } from "@/hooks/use-missions";

export default function MissionsPage() {
  const { data: missions, isLoading, isError } = useMissions();

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">Missions</h1>
        <MissionForm />
      </div>

      {isLoading && <Skeleton className="h-48 w-full" />}
      {isError && <p className="text-sm text-destructive">Could not load missions.</p>}
      {missions && <MissionBoard missions={missions} />}
    </div>
  );
}
