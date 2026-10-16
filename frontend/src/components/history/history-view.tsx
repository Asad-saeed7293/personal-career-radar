"use client";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useMissions } from "@/hooks/use-missions";
import { useSchedulerRuns } from "@/hooks/use-settings";
import { useSourceRuns } from "@/hooks/use-source-runs";
import { formatKarachi } from "@/lib/format";

export function HistoryView() {
  const { data: sourceRuns, isLoading: sourceLoading } = useSourceRuns();
  const { data: schedulerRuns, isLoading: schedulerLoading } = useSchedulerRuns();
  const { data: missions, isLoading: missionsLoading } = useMissions();

  const now = Date.now();
  const completedOrOverdue =
    missions?.filter(
      (mission) =>
        mission.status === "completed" ||
        (mission.status !== "skipped" && new Date(mission.deadline_at).getTime() < now),
    ) ?? [];

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">History</h1>

      <Card>
        <CardHeader>
          <CardTitle>Source refresh runs</CardTitle>
        </CardHeader>
        <CardContent>
          {sourceLoading && <Skeleton className="h-24 w-full" />}
          {sourceRuns && sourceRuns.length === 0 && (
            <p className="text-sm text-muted-foreground">No source runs yet.</p>
          )}
          {sourceRuns && sourceRuns.length > 0 && (
            <ul className="flex flex-col gap-1 text-sm">
              {sourceRuns.map((run) => (
                <li key={run.id} className="flex justify-between gap-4 text-muted-foreground">
                  <span>{formatKarachi(run.started_at)}</span>
                  <span>{run.status}</span>
                  <span>{run.items_new} new</span>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Scheduler runs</CardTitle>
        </CardHeader>
        <CardContent>
          {schedulerLoading && <Skeleton className="h-24 w-full" />}
          {schedulerRuns && schedulerRuns.length === 0 && (
            <p className="text-sm text-muted-foreground">No scheduled runs yet.</p>
          )}
          {schedulerRuns && schedulerRuns.length > 0 && (
            <ul className="flex flex-col gap-1 text-sm">
              {schedulerRuns.map((run) => (
                <li key={run.id} className="flex justify-between gap-4 text-muted-foreground">
                  <span>{run.job_name}</span>
                  <span>{formatKarachi(run.started_at)}</span>
                  <span>{run.status}</span>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Completed / overdue missions</CardTitle>
        </CardHeader>
        <CardContent>
          {missionsLoading && <Skeleton className="h-24 w-full" />}
          {completedOrOverdue.length === 0 && (
            <p className="text-sm text-muted-foreground">No completed or overdue missions yet.</p>
          )}
          {completedOrOverdue.length > 0 && (
            <ul className="flex flex-col gap-1 text-sm">
              {completedOrOverdue.map((mission) => (
                <li key={mission.id} className="flex justify-between gap-4 text-muted-foreground">
                  <span>{mission.title}</span>
                  <span>{mission.status}</span>
                </li>
              ))}
            </ul>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
