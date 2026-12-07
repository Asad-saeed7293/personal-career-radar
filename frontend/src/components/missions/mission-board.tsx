"use client";

import Link from "next/link";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useUpdateMissionStatus } from "@/hooks/use-missions";
import type { Mission, MissionStatus } from "@/lib/types";

const STATUSES: { values: MissionStatus[]; label: string }[] = [
  { values: ["inbox", "ready"], label: "Planned" },
  { values: ["in_progress", "blocked"], label: "In Progress" },
  { values: ["completed"], label: "Completed" },
  { values: ["skipped"], label: "Skipped" },
];

export function MissionBoard({ missions }: { missions: Mission[] }) {
  const updateStatus = useUpdateMissionStatus();

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
      {STATUSES.map((column) => {
        const columnMissions = missions.filter((mission) => column.values.includes(mission.status));
        return (
          <div key={column.label} className="flex min-w-0 flex-col gap-2">
            <h3 className="text-sm font-semibold text-muted-foreground">
              {column.label} ({columnMissions.length})
            </h3>
            {columnMissions.map((mission) => (
              <Card key={mission.id}>
                <CardHeader>
                  <CardTitle className="text-sm">
                    <Link href={`/missions/${mission.id}`} className="hover:underline">
                      {mission.title}
                    </Link>
                  </CardTitle>
                </CardHeader>
                <CardContent className="flex flex-col gap-2 text-xs text-muted-foreground">
                  <span>Priority: {mission.priority}</span>
                  <span>Effort: {mission.estimated_hours} hours</span>
                  <span>Deadline: {mission.deadline_at.slice(0, 10)}</span>
                  {mission.scheduled_for && <span>Scheduled: {mission.scheduled_for.slice(0, 10)}</span>}
                  {mission.documentation_links[0] && (
                    <a href={mission.documentation_links[0]} target="_blank" rel="noreferrer" className="underline">
                      Original resource
                    </a>
                  )}
                  {mission.status === "completed" ? (
                    <span className="rounded-full bg-primary/10 px-2 py-1 text-primary">Completed with evidence</span>
                  ) : (
                    <label className="flex flex-col gap-1">
                      Status
                      <select
                        aria-label={`Status for ${mission.title}`}
                        value={mission.status}
                        disabled={updateStatus.isPending}
                        onChange={(event) =>
                          updateStatus.mutate({ missionId: mission.id, status: event.target.value })
                        }
                        className="h-8 rounded-md border border-input bg-transparent px-2 text-xs"
                      >
                        {[
                          { value: "inbox", label: "Planned" },
                          { value: "in_progress", label: "In Progress" },
                          { value: "skipped", label: "Skipped" },
                        ].map((status) => (
                          <option key={status.value} value={status.value}>
                            {status.label}
                          </option>
                        ))}
                      </select>
                    </label>
                  )}
                </CardContent>
              </Card>
            ))}
            {columnMissions.length === 0 && <p className="text-xs text-muted-foreground">No missions</p>}
          </div>
        );
      })}
    </div>
  );
}
