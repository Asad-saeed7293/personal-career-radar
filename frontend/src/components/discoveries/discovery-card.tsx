"use client";

import { useState } from "react";
import { Bookmark, Check, Eye, ExternalLink, Target, X } from "lucide-react";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useUpdateDiscoveryState } from "@/hooks/use-discoveries";
import { useCreateMission } from "@/hooks/use-missions";
import type { Discovery, MissionStatus } from "@/lib/types";

function DiscoveryPlanForm({ discovery, onClose }: { discovery: Discovery; onClose: () => void }) {
  const createMission = useCreateMission();
  const [title, setTitle] = useState(`Apply: ${discovery.title}`.slice(0, 256));
  const [outcome, setOutcome] = useState(`Apply one relevant idea from "${discovery.title}" to a small BI/data workflow.`);
  const [why, setWhy] = useState(discovery.career_relevance_reason ?? "");
  const [steps, setSteps] = useState(
    `Read or explore the original resource.\nIdentify one technique that fits my current BI/data work.\nBuild a small example using a safe sample dataset.\nRecord what worked, limitations, and a next step.`,
  );
  const [criteria, setCriteria] = useState(
    "The original resource and key idea are noted.\nA small practical example is completed.\nResults and limitations are documented.",
  );
  const [prerequisites, setPrerequisites] = useState("Review the linked source and use a non-sensitive sample dataset.");
  const [minutes, setMinutes] = useState(Math.min(120, Math.max(15, discovery.estimated_learning_minutes ?? 45)));
  const [deadline, setDeadline] = useState(() => new Date(Date.now() + 24 * 60 * 60 * 1000).toISOString().slice(0, 16));
  const [priority, setPriority] = useState(3);
  const [status, setStatus] = useState<MissionStatus>("inbox");

  return (
    <form
      className="flex flex-col gap-2 rounded-md border bg-background p-3 text-sm"
      onSubmit={(event) => {
        event.preventDefault();
        createMission.mutate(
          {
            discovery_id: discovery.id,
            source_url: discovery.url,
            recommended_action: discovery.recommended_action,
            title,
            objective: outcome,
            outcome,
            use_case: why,
            prerequisites,
            plan_steps: steps.split("\n").map((value) => value.trim()).filter(Boolean),
            acceptance_criteria: criteria.split("\n").map((value) => value.trim()).filter(Boolean),
            estimated_hours: Math.max(0.25, minutes / 60),
            estimated_minutes: minutes,
            priority,
            status,
            deadline_at: new Date(deadline).toISOString(),
          },
          { onSuccess: onClose },
        );
      }}
    >
      <h3 className="font-medium">Add this source to My Plan</h3>
      <label className="flex flex-col gap-1">Task title
        <input className="rounded border bg-transparent px-2 py-1.5" value={title} maxLength={256} required onChange={(event) => setTitle(event.target.value)} />
      </label>
      <label className="flex flex-col gap-1">Outcome
        <textarea className="rounded border bg-transparent px-2 py-1.5" rows={2} value={outcome} required onChange={(event) => setOutcome(event.target.value)} />
      </label>
      <label className="flex flex-col gap-1">Why this is useful
        <textarea className="rounded border bg-transparent px-2 py-1.5" rows={2} value={why} onChange={(event) => setWhy(event.target.value)} />
      </label>
      <label className="flex flex-col gap-1">Practical steps (one per line)
        <textarea className="rounded border bg-transparent px-2 py-1.5" rows={4} value={steps} onChange={(event) => setSteps(event.target.value)} />
      </label>
      <label className="flex flex-col gap-1">Prerequisites
        <textarea className="rounded border bg-transparent px-2 py-1.5" rows={2} value={prerequisites} onChange={(event) => setPrerequisites(event.target.value)} />
      </label>
      <label className="flex flex-col gap-1">Acceptance criteria (one per line)
        <textarea className="rounded border bg-transparent px-2 py-1.5" rows={3} value={criteria} onChange={(event) => setCriteria(event.target.value)} />
      </label>
      <div className="grid gap-2 sm:grid-cols-3">
        <label className="flex flex-col gap-1">Time (minutes)
          <input type="number" min={5} max={480} className="rounded border bg-transparent px-2 py-1.5" value={minutes} onChange={(event) => setMinutes(Number(event.target.value))} />
        </label>
        <label className="flex flex-col gap-1">Priority
          <select className="rounded border bg-transparent px-2 py-1.5" value={priority} onChange={(event) => setPriority(Number(event.target.value))}>
            {[1, 2, 3, 4, 5].map((value) => <option key={value} value={value}>{value}</option>)}
          </select>
        </label>
        <label className="flex flex-col gap-1">Status
          <select className="rounded border bg-transparent px-2 py-1.5" value={status} onChange={(event) => setStatus(event.target.value as MissionStatus)}>
            <option value="inbox">Planned</option>
            <option value="in_progress">In Progress</option>
            <option value="skipped">Skipped</option>
          </select>
        </label>
        <label className="flex flex-col gap-1">Deadline
          <input type="datetime-local" className="rounded border bg-transparent px-2 py-1.5" value={deadline} onChange={(event) => setDeadline(event.target.value)} />
        </label>
      </div>
      <div className="flex flex-wrap gap-2">
        <Button type="submit" size="sm" disabled={createMission.isPending || minutes < 5 || !deadline}>
          {createMission.isPending ? "Adding..." : "Save task linked to this source"}
        </Button>
        <Button type="button" size="sm" variant="ghost" onClick={onClose}>Cancel</Button>
      </div>
      {createMission.isError && <p role="alert" className="text-xs text-destructive">{createMission.error.message}</p>}
    </form>
  );
}

export function DiscoveryCard({ discovery }: { discovery: Discovery }) {
  const [planOpen, setPlanOpen] = useState(false);
  const updateState = useUpdateDiscoveryState();
  const breakdown = Object.entries(discovery.score_breakdown).filter(([, score]) => score > 0);

  return (
    <Card className={discovery.is_read ? "opacity-75" : "ring-primary/20"}>
      <CardHeader className="flex flex-row items-start justify-between gap-3">
        <div className="min-w-0">
          <CardTitle className="text-base leading-snug">
            <a href={discovery.url} target="_blank" rel="noreferrer" className="hover:text-primary hover:underline">
              {discovery.title}
              <ExternalLink aria-hidden="true" className="ml-1 inline size-3.5 opacity-50" />
            </a>
          </CardTitle>
          <div className="mt-2 flex flex-wrap gap-2">
            {discovery.source_slug && <Badge variant="outline">{discovery.source_slug.replace(/_/g, " ")}</Badge>}
            <Badge variant="secondary">{discovery.category.replace(/_/g, " ")}</Badge>
            <Badge variant="outline">
              {discovery.published_at ? `Published ${discovery.published_at.slice(0, 10)}` : "Date unavailable"}
            </Badge>
            <Badge variant="outline">{discovery.implementation_potential} potential</Badge>
            {discovery.is_bookmarked && <Badge>Saved</Badge>}
            {discovery.is_read && <Badge variant="outline">Read</Badge>}
            {discovery.is_dismissed && <Badge variant="outline">Dismissed</Badge>}
          </div>
        </div>
        <div className="shrink-0 text-right">
          <span className="block text-lg font-semibold tabular-nums">{Math.round(discovery.relevance_score)}</span>
          <span className="text-[11px] text-muted-foreground">relevance</span>
        </div>
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        <p className="line-clamp-3 text-sm leading-relaxed text-muted-foreground">{discovery.summary}</p>
        {discovery.category === "podcast_episode" && (
          <p className="text-xs text-muted-foreground">
            Episode link from the show feed. Transcript or detailed episode notes are shown only when supplied by the source.
          </p>
        )}
        <div className="rounded-md bg-muted/50 px-3 py-2 text-sm">
          <p className="font-medium">
            {discovery.career_relevance_reason ?? "Career match has not been scored."}
          </p>
          <p className="mt-1 text-xs text-muted-foreground">
            {discovery.recommended_action ?? "Review"} · ~{discovery.estimated_learning_minutes ?? 15} min
            {discovery.age_label ? ` · ${discovery.age_label}` : ""}
            {discovery.is_stale ? " · Older item" : ""}
          </p>
        </div>
        {discovery.category === "github_repo" && (
          <div className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground">
            {discovery.repository_language && <span>{discovery.repository_language}</span>}
            {typeof discovery.repository_stars === "number" && (
              <span>{discovery.repository_stars.toLocaleString()} total stars (popularity)</span>
            )}
            {discovery.repository_owner && <span>Owner: {discovery.repository_owner}</span>}
            {discovery.repository_license && <span>License: {discovery.repository_license}</span>}
            {typeof discovery.repository_forks === "number" && <span>{discovery.repository_forks.toLocaleString()} forks</span>}
            {discovery.repository_topics?.length ? <span>Topics: {discovery.repository_topics.join(", ")}</span> : null}
            {discovery.repository_activity_at && <span>Last pushed {discovery.repository_activity_at.slice(0, 10)}</span>}
          </div>
        )}
        <details className="text-xs text-muted-foreground">
          <summary className="w-fit cursor-pointer select-none hover:text-foreground">
            Why it was selected
          </summary>
          <p className="mt-2">
            General relevance score: {Math.round(discovery.relevance_score)}. Career match score:{" "}
            {discovery.career_relevance_score ?? 0}. Star counts indicate total popularity; this app does not infer
            star growth when GitHub does not supply a growth metric.
            {breakdown.length > 0 && (
              <> Positive signals: {breakdown.map(([signal]) => signal.replace(/_/g, " ")).join(", ")}.</>
            )}
          </p>
        </details>
        <div className="flex flex-wrap items-center gap-2 border-t pt-3">
          <Button size="sm" variant="outline" aria-expanded={planOpen} onClick={() => setPlanOpen((open) => !open)}>
            <Target className="mr-1.5 size-4" />
            {planOpen ? "Close task form" : "Add to My Plan"}
          </Button>
          <Button
            size="sm"
            variant="ghost"
            aria-pressed={discovery.is_bookmarked}
            aria-label={discovery.is_bookmarked ? "Remove saved discovery" : "Save discovery"}
            disabled={updateState.isPending}
            onClick={() =>
              updateState.mutate({ discoveryId: discovery.id, isBookmarked: !discovery.is_bookmarked })
            }
          >
            <Bookmark className="mr-1.5 size-4" />
            {discovery.is_bookmarked ? "Saved" : "Save"}
          </Button>
          <Button
            size="sm"
            variant="ghost"
            aria-label={discovery.is_dismissed ? "Restore discovery" : "Dismiss discovery"}
            disabled={updateState.isPending}
            onClick={() =>
              updateState.mutate({ discoveryId: discovery.id, isDismissed: !discovery.is_dismissed })
            }
          >
            <X className="mr-1.5 size-4" />
            {discovery.is_dismissed ? "Restore" : "Dismiss"}
          </Button>
          <Button
            size="sm"
            variant="ghost"
            aria-pressed={discovery.is_read}
            disabled={updateState.isPending}
            onClick={() => updateState.mutate({ discoveryId: discovery.id, isRead: !discovery.is_read })}
          >
            {discovery.is_read ? <Check className="mr-1.5 size-4" /> : <Eye className="mr-1.5 size-4" />}
            {discovery.is_read ? "Read" : "Mark read"}
          </Button>
          {updateState.isError && <span role="alert" className="text-xs text-destructive">{updateState.error.message}</span>}
        </div>
        {planOpen && <DiscoveryPlanForm discovery={discovery} onClose={() => setPlanOpen(false)} />}
      </CardContent>
    </Card>
  );
}
