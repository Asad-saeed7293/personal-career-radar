"use client";

import { useEffect, useState } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useSettings, useUpdateSettings } from "@/hooks/use-settings";

export default function SettingsPage() {
  const { data: settings, isLoading, isError } = useSettings();
  const updateSettings = useUpdateSettings();
  const [hour, setHour] = useState(8);
  const [minute, setMinute] = useState(0);

  useEffect(() => {
    if (settings) {
      setHour(settings.scheduler_hour);
      setMinute(settings.scheduler_minute);
    }
  }, [settings]);

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">Settings</h1>

      {isLoading && <Skeleton className="h-48 w-full" />}
      {isError && <p className="text-sm text-destructive">Could not load settings.</p>}

      {settings && (
        <>
          {!settings.llm_configured && (
            <Card>
              <CardHeader>
                <CardTitle>LLM not configured</CardTitle>
              </CardHeader>
              <CardContent className="text-sm text-muted-foreground">
                No LLM provider is configured. Discovery collection, scoring, and basic mission templates still
                work fully. To enable richer AI-generated briefings and missions, set{" "}
                <code className="rounded bg-muted px-1">OPENAI_API_KEY</code> (and optionally{" "}
                <code className="rounded bg-muted px-1">OPENAI_BASE_URL</code> /{" "}
                <code className="rounded bg-muted px-1">OPENAI_MODEL</code>) in{" "}
                <code className="rounded bg-muted px-1">backend/.env</code> and restart the backend.
              </CardContent>
            </Card>
          )}

          {settings.llm_configured && (
            <Card>
              <CardHeader>
                <CardTitle>LLM configured</CardTitle>
              </CardHeader>
              <CardContent className="text-sm text-muted-foreground">
                An LLM provider is configured and used for briefings, missions, and recaps.
              </CardContent>
            </Card>
          )}

          <Card>
            <CardHeader>
              <CardTitle>Daily schedule (Asia/Karachi)</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-wrap items-end gap-3">
              <label className="flex flex-col gap-1 text-sm">
                Hour
                <Input
                  type="number"
                  min={0}
                  max={23}
                  value={hour}
                  onChange={(event) => setHour(Number(event.target.value))}
                  className="w-24"
                />
              </label>
              <label className="flex flex-col gap-1 text-sm">
                Minute
                <Input
                  type="number"
                  min={0}
                  max={59}
                  value={minute}
                  onChange={(event) => setMinute(Number(event.target.value))}
                  className="w-24"
                />
              </label>
              <Button
                onClick={() => updateSettings.mutate({ scheduler_hour: hour, scheduler_minute: minute })}
                disabled={updateSettings.isPending}
              >
                {updateSettings.isPending ? "Saving..." : "Save schedule"}
              </Button>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle>Enabled sources</CardTitle>
            </CardHeader>
            <CardContent className="flex flex-wrap gap-2 text-sm">
              {settings.enabled_source_slugs.map((slug) => (
                <span key={slug} className="rounded-md bg-muted px-2 py-1">
                  {slug}
                </span>
              ))}
            </CardContent>
          </Card>
        </>
      )}
    </div>
  );
}
