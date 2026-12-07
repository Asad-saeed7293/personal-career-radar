"use client";

import { useState } from "react";

import { AcceptanceCriteriaList } from "@/components/missions/acceptance-criteria-list";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useMission, useUpdateMission, useUpdateMissionStatus } from "@/hooks/use-missions";
import { formatKarachi } from "@/lib/format";
import type { Mission, MissionStatus } from "@/lib/types";

const STATUSES: { value: MissionStatus; label: string }[] = [
  { value: "inbox", label: "Planned" },
  { value: "in_progress", label: "In Progress" },
  { value: "skipped", label: "Skipped" },
];

function MissionTaskEditor({ mission }: { mission: Mission }) {
  const updateMission = useUpdateMission();
  const [draft, setDraft] = useState({
    title: mission.title,
    objective: mission.objective,
    use_case: mission.use_case,
    prerequisites: mission.prerequisites,
    plan_steps: mission.plan_steps.join("\n"),
    acceptance_criteria: mission.acceptance_criteria.map((criterion) => criterion.description).join("\n"),
    estimated_hours: mission.estimated_hours,
    priority: mission.priority,
    deadline_date: mission.deadline_at.slice(0, 10),
    scheduled_date: mission.scheduled_for?.slice(0, 10) ?? "",
    task_notes: mission.completion_notes ?? "",
  });

  return (
    <Card>
      <CardHeader>
        <CardTitle>Edit learning task</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-2 text-sm">
        <p className="text-xs text-muted-foreground">
          {mission.generation_provider === "manual"
            ? "Manually created recommendation."
            : mission.generation_provider === "template" || mission.generation_provider === "unknown"
              ? "Recommendation generated with deterministic templates."
              : `Recommendation generated with ${mission.generation_provider}.`}
        </p>
        <label className="flex flex-col gap-1">
          Task title
          <input className="rounded-md border bg-transparent px-3 py-2" value={draft.title}
            onChange={(event) => setDraft({ ...draft, title: event.target.value })} />
        </label>
        <label className="flex flex-col gap-1">
          Outcome
          <textarea className="rounded-md border bg-transparent px-3 py-2" rows={2} value={draft.objective}
            onChange={(event) => setDraft({ ...draft, objective: event.target.value })} />
        </label>
        <label className="flex flex-col gap-1">
          Why it matters / application
          <textarea className="rounded-md border bg-transparent px-3 py-2" rows={2} value={draft.use_case}
            onChange={(event) => setDraft({ ...draft, use_case: event.target.value })} />
        </label>
        <label className="flex flex-col gap-1">
          Prerequisites
          <textarea className="rounded-md border bg-transparent px-3 py-2" rows={2} value={draft.prerequisites}
            onChange={(event) => setDraft({ ...draft, prerequisites: event.target.value })} />
        </label>
        <label className="flex flex-col gap-1">
          Practical steps (one per line)
          <textarea className="rounded-md border bg-transparent px-3 py-2" rows={5} value={draft.plan_steps}
            onChange={(event) => setDraft({ ...draft, plan_steps: event.target.value })} />
        </label>
        <label className="flex flex-col gap-1">
          Acceptance criteria (one per line)
          <textarea className="rounded-md border bg-transparent px-3 py-2" rows={4} value={draft.acceptance_criteria}
            onChange={(event) => setDraft({ ...draft, acceptance_criteria: event.target.value })} />
        </label>
        <div className="grid gap-3 sm:grid-cols-3">
          <label className="flex flex-col gap-1">
            Effort (hours)
            <input type="number" min={0.25} max={80} step={0.25} className="rounded-md border bg-transparent px-3 py-2"
              value={draft.estimated_hours} onChange={(event) => setDraft({ ...draft, estimated_hours: Number(event.target.value) })} />
          </label>
          <label className="flex flex-col gap-1">
            Priority (0-5)
            <input type="number" min={0} max={5} className="rounded-md border bg-transparent px-3 py-2"
              value={draft.priority} onChange={(event) => setDraft({ ...draft, priority: Number(event.target.value) })} />
          </label>
          <label className="flex flex-col gap-1">
            Deadline
            <input type="date" className="rounded-md border bg-transparent px-3 py-2" value={draft.deadline_date}
              onChange={(event) => setDraft({ ...draft, deadline_date: event.target.value })} />
          </label>
          <label className="flex flex-col gap-1">
            Scheduled work date
            <input type="date" className="rounded-md border bg-transparent px-3 py-2" value={draft.scheduled_date}
              onChange={(event) => setDraft({ ...draft, scheduled_date: event.target.value })} />
          </label>
        </div>
        <label className="flex flex-col gap-1">
          Task notes
          <textarea className="rounded-md border bg-transparent px-3 py-2" rows={3} value={draft.task_notes}
            onChange={(event) => setDraft({ ...draft, task_notes: event.target.value })} />
        </label>
        <Button
          className="w-fit"
          disabled={updateMission.isPending || !draft.title.trim() || !draft.objective.trim()}
          onClick={() => updateMission.mutate({
            missionId: mission.id,
            title: draft.title.trim(),
            objective: draft.objective.trim(),
            use_case: draft.use_case,
            prerequisites: draft.prerequisites,
            plan_steps: draft.plan_steps.split("\n").map((step) => step.trim()).filter(Boolean),
            acceptance_criteria: draft.acceptance_criteria.split("\n").map((item) => item.trim()).filter(Boolean),
            estimated_hours: draft.estimated_hours,
            priority: draft.priority,
            deadline_at: `${draft.deadline_date}T23:59:00+05:00`,
            scheduled_for: draft.scheduled_date ? `${draft.scheduled_date}T09:00:00+05:00` : null,
            completion_notes: draft.task_notes || null,
          })}
        >
          {updateMission.isPending ? "Saving..." : "Save task details"}
        </Button>
        {updateMission.isError && <p role="alert" className="text-destructive">Could not save task: {updateMission.error.message}</p>}
        {updateMission.isSuccess && <p role="status">Task details saved.</p>}
      </CardContent>
    </Card>
  );
}

export function MissionDetail({ missionId }: { missionId: number }) {
  const [evidence, setEvidence] = useState("");
  const { data: mission, isLoading, isError, refetch, isFetching } = useMission(missionId);
  const updateStatus = useUpdateMissionStatus();
  if (isLoading) return <Skeleton className="h-64 w-full" />;
  if (isError || !mission) {
    return (
      <div role="alert" className="flex items-center gap-3 text-sm text-destructive">
        <span>Could not load this mission.</span>
        <Button size="sm" variant="outline" disabled={isFetching} onClick={() => refetch()}>
          {isFetching ? "Retrying..." : "Retry"}
        </Button>
      </div>
    );
  }

  const hasCriteria = mission.acceptance_criteria.length > 0;
  const allCriteriaMet = mission.acceptance_criteria.every((criterion) => criterion.is_met);
  const canComplete = evidence.trim().length > 0 && (!hasCriteria || allCriteriaMet);

  return (
    <div className="flex flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold">{mission.title}</h1>
        <p className="text-sm text-muted-foreground">Deadline: {formatKarachi(mission.deadline_at)}</p>
      </div>

      <MissionTaskEditor key={mission.id} mission={mission} />

      {mission.documentation_links.length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle>Source material</CardTitle>
          </CardHeader>
          <CardContent>
            <ul className="list-disc space-y-1 pl-4 text-sm">
              {mission.documentation_links.map((url) => (
                <li key={url}>
                  <a href={url} target="_blank" rel="noreferrer" className="break-all underline">
                    {url}
                  </a>
                </li>
              ))}
            </ul>
          </CardContent>
        </Card>
      )}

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
          <CardTitle>Mission progress</CardTitle>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <div className="flex flex-wrap gap-2">
            {STATUSES.map((status) => (
              <Button
                key={status.value}
                size="sm"
                aria-pressed={mission.status === status.value}
                variant={mission.status === status.value ? "default" : "outline"}
                disabled={updateStatus.isPending || mission.status === "completed"}
                onClick={() => updateStatus.mutate({ missionId: mission.id, status: status.value })}
              >
                {status.label}
              </Button>
            ))}
          </div>
          {mission.status !== "completed" && (
            <div className="flex flex-col gap-2 border-t pt-4">
              <label htmlFor="mission-evidence" className="text-sm font-medium">Completion evidence</label>
              <p className="text-xs text-muted-foreground">
                Record what you built or tested, the result, and a link to the artifact if available.
                {hasCriteria && !allCriteriaMet ? " Check off each acceptance criterion before completing." : ""}
              </p>
              <textarea
                id="mission-evidence"
                value={evidence}
                onChange={(event) => setEvidence(event.target.value)}
                rows={4}
                maxLength={8000}
                placeholder="Example: Built a small SQL-to-insight prototype, added 3 tests, and documented the trade-offs. Artifact: ..."
                className="min-h-24 w-full resize-y rounded-md border border-input bg-transparent px-3 py-2 text-sm shadow-xs focus-visible:outline-2 focus-visible:outline-ring"
              />
              <Button
                className="w-fit"
                disabled={!canComplete || updateStatus.isPending}
                onClick={() =>
                  updateStatus.mutate({
                    missionId: mission.id,
                    status: "completed",
                    completionNotes: evidence.trim(),
                  })
                }
              >
                {updateStatus.isPending ? "Saving..." : "Submit evidence & complete"}
              </Button>
            </div>
          )}
          {updateStatus.isError && (
            <p role="alert" className="text-sm text-destructive">
              Could not save mission progress: {updateStatus.error.message}
            </p>
          )}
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
