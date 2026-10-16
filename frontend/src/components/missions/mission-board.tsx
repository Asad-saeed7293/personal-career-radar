"use client";

import Link from "next/link";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useUpdateMissionStatus } from "@/hooks/use-missions";
import type { Mission, MissionStatus } from "@/lib/types";

const STATUSES: { value: MissionStatus; label: string }[] = [
  { value: "inbox", label: "Inbox" },
  { value: "ready", label: "Ready" },
  { value: "in_progress", label: "In Progress" },
  { value: "blocked", label: "Blocked" },
  { value: "completed", label: "Completed" },
  { value: "skipped", label: "Skipped" },
];

export function MissionBoard({ missions }: { missions: Mission[] }) {
  const updateStatus = useUpdateMissionStatus();

  return (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
      {STATUSES.map((column) => {
        const columnMissions = missions.filter((mission) => mission.status === column.value);
        return (
          <div key={column.value} className="flex flex-col gap-2">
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
                  <label className="flex flex-col gap-1">
                    Status
                    <select
                      aria-label={`Status for ${mission.title}`}
                      value={mission.status}
                      onChange={(event) =>
                        updateStatus.mutate({ missionId: mission.id, status: event.target.value })
                      }
                      className="h-8 rounded-md border border-input bg-transparent px-2 text-xs"
                    >
                      {STATUSES.map((status) => (
                        <option key={status.value} value={status.value}>
                          {status.label}
                        </option>
                      ))}
                    </select>
                  </label>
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
