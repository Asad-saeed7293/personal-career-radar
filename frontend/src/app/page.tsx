"use client";

import Link from "next/link";

import { ActivityChart } from "@/components/charts/activity-chart";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { useDashboardMetrics } from "@/hooks/use-dashboard-metrics";

export default function DashboardPage() {
  const { data, isLoading, isError } = useDashboardMetrics();

  const missionData = data ? Object.entries(data.missions_by_status).map(([name, value]) => ({ name, value })) : [];
  const skillData = data ? Object.entries(data.skills_by_level).map(([name, value]) => ({ name, value })) : [];
  const openMissions = data
    ? Object.entries(data.missions_by_status)
        .filter(([status]) => status !== "completed" && status !== "skipped")
        .reduce((sum, [, count]) => sum + count, 0)
    : 0;
  const skillsTracked = data ? Object.values(data.skills_by_level).reduce((sum, count) => sum + count, 0) : 0;

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">Overview</h1>

      {isError && <p className="text-sm text-destructive">Could not load dashboard metrics. Is the backend running?</p>}

      {isLoading && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {Array.from({ length: 4 }).map((_, index) => (
            <Skeleton key={index} className="h-24 w-full" />
          ))}
        </div>
      )}

      {data && (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card>
              <CardHeader>
                <CardTitle className="text-sm font-medium text-muted-foreground">Total discoveries</CardTitle>
              </CardHeader>
              <CardContent className="text-3xl font-semibold">{data.total_discoveries}</CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm font-medium text-muted-foreground">New today</CardTitle>
              </CardHeader>
              <CardContent className="text-3xl font-semibold">{data.new_today}</CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm font-medium text-muted-foreground">Open missions</CardTitle>
              </CardHeader>
              <CardContent className="text-3xl font-semibold">{openMissions}</CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle className="text-sm font-medium text-muted-foreground">Skills tracked</CardTitle>
              </CardHeader>
              <CardContent className="text-3xl font-semibold">{skillsTracked}</CardContent>
            </Card>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader>
                <CardTitle>Missions by status</CardTitle>
              </CardHeader>
              <CardContent>
                {missionData.length > 0 ? (
                  <ActivityChart data={missionData} />
                ) : (
                  <p className="text-sm text-muted-foreground">
                    No missions yet.{" "}
                    <Link href="/discoveries" className="underline">
                      Browse discoveries
                    </Link>{" "}
                    to create one.
                  </p>
                )}
              </CardContent>
            </Card>
            <Card>
              <CardHeader>
                <CardTitle>Skills by level</CardTitle>
              </CardHeader>
              <CardContent>
                {skillData.length > 0 ? (
                  <ActivityChart data={skillData} />
                ) : (
                  <p className="text-sm text-muted-foreground">
                    No skills tracked yet. Complete a mission to start building your skill profile.
                  </p>
                )}
              </CardContent>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
