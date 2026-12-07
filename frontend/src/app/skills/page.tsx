"use client";

import { SkillRadar } from "@/components/charts/skill-radar";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useRoadmap, useSkills } from "@/hooks/use-skills";

export default function SkillsPage() {
  const { data: skills, isLoading, isError, refetch, isFetching } = useSkills();
  const { data: roadmap } = useRoadmap();

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">Skills & Roadmap</h1>

      {isLoading && <Skeleton className="h-48 w-full" />}
      {isError && (
        <p role="alert" className="flex items-center gap-3 text-sm text-destructive">
          Could not load skills.
          <Button size="sm" variant="outline" disabled={isFetching} onClick={() => refetch()}>
            {isFetching ? "Retrying..." : "Retry"}
          </Button>
        </p>
      )}

      {skills && skills.length === 0 && (
        <p className="text-sm text-muted-foreground">
          No skills tracked yet. Complete a mission to start building your skill profile.
        </p>
      )}

      {skills && skills.length > 0 && (
        <div className="grid gap-4 lg:grid-cols-2">
          <Card>
            <CardHeader>
              <CardTitle>Skill levels</CardTitle>
            </CardHeader>
            <CardContent>
              <SkillRadar data={skills.map((skill) => ({ name: skill.name, level: skill.level }))} />
            </CardContent>
          </Card>
          <Card>
            <CardHeader>
              <CardTitle>Current levels</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-wrap gap-2">
              {skills.map((skill) => (
                <Badge key={skill.id} variant="secondary">
                  {skill.name}: {skill.level}
                </Badge>
              ))}
            </CardContent>
          </Card>
        </div>
      )}

      {roadmap && (
        <Card>
          <CardHeader>
            <CardTitle>Learning roadmap</CardTitle>
          </CardHeader>
          <CardContent className="grid gap-4 sm:grid-cols-3">
            <div>
              <h4 className="mb-2 text-sm font-semibold">30 days</h4>
              <ul className="list-disc space-y-1 pl-4 text-sm text-muted-foreground">
                {roadmap.thirty_day.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
            <div>
              <h4 className="mb-2 text-sm font-semibold">60 days</h4>
              <ul className="list-disc space-y-1 pl-4 text-sm text-muted-foreground">
                {roadmap.sixty_day.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
            <div>
              <h4 className="mb-2 text-sm font-semibold">90 days</h4>
              <ul className="list-disc space-y-1 pl-4 text-sm text-muted-foreground">
                {roadmap.ninety_day.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
