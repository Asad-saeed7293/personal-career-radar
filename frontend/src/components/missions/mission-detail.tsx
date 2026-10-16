"use client";

import { AcceptanceCriteriaList } from "@/components/missions/acceptance-criteria-list";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useMission, useUpdateMissionStatus } from "@/hooks/use-missions";
import { formatKarachi } from "@/lib/format";
import type { MissionStatus } from "@/lib/types";

const STATUSES: { value: MissionStatus; label: string }[] = [
  { value: "inbox", label: "Inbox" },
  { value: "ready", label: "Ready" },
  { value: "in_progress", label: "In Progress" },
  { value: "blocked", label: "Blocked" },
  { value: "completed", label: "Completed" },
  { value: "skipped", label: "Skipped" },
];

export function MissionDetail({ missionId }: { missionId: number }) {
  const { data: mission, isLoading, isError } = useMission(missionId);
  const updateStatus = useUpdateMissionStatus();

  if (isLoading) return <Skeleton className="h-64 w-full" />;
  if (isError || !mission) return <p className="text-sm text-destructive">Could not load this mission.</p>;

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold">{mission.title}</h1>
        <p className="text-sm text-muted-foreground">Deadline: {formatKarachi(mission.deadline_at)}</p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Objective</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-2 text-sm">
          <p>{mission.objective}</p>
          <p className="text-muted-foreground">Use case: {mission.use_case}</p>
        </CardContent>
      </Card>

      {mission.plan_steps.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Plan</CardTitle>
          </CardHeader>
          <CardContent>
            <ol className="list-decimal space-y-1 pl-4 text-sm">
              {mission.plan_steps.map((step, index) => (
                <li key={index}>{step}</li>
              ))}
            </ol>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader>
          <CardTitle>Acceptance criteria</CardTitle>
        </CardHeader>
        <CardContent>
          <AcceptanceCriteriaList missionId={mission.id} criteria={mission.acceptance_criteria} />
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle>Status</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-wrap gap-2">
          {STATUSES.map((status) => (
            <Button
              key={status.value}
              size="sm"
              variant={mission.status === status.value ? "default" : "outline"}
              onClick={() => updateStatus.mutate({ missionId: mission.id, status: status.value })}
            >
              {status.label}
            </Button>
          ))}
        </CardContent>
      </Card>

      {mission.completion_notes && (
        <Card>
          <CardHeader>
            <CardTitle>Completion notes</CardTitle>
          </CardHeader>
          <CardContent className="whitespace-pre-wrap text-sm">{mission.completion_notes}</CardContent>
        </Card>
      )}
    </div>
  );
}
