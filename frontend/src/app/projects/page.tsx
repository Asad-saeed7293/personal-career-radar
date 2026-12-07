"use client";

import { useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { useCreateProject, useProjects } from "@/hooks/use-projects";

export default function ProjectsPage() {
  const { data: projects, isLoading, isError, refetch, isFetching } = useProjects();
  const createProject = useCreateProject();
  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    createProject.mutate(
      { title, description, tags: [] },
      {
        onSuccess: () => {
          setTitle("");
          setDescription("");
        },
      },
    );
  };

  return (
    <div className="flex flex-col gap-6">
      <h1 className="text-2xl font-semibold">Projects</h1>

      <Card>
        <CardHeader>
          <CardTitle>Add a portfolio project</CardTitle>
        </CardHeader>
        <CardContent>
          <form onSubmit={handleSubmit} className="flex flex-col gap-3 sm:flex-row sm:items-end">
            <label className="flex flex-1 flex-col gap-1 text-sm">
              Title
              <Input value={title} onChange={(event) => setTitle(event.target.value)} required />
            </label>
            <label className="flex flex-1 flex-col gap-1 text-sm">
              Description
              <Input value={description} onChange={(event) => setDescription(event.target.value)} required />
            </label>
            <Button type="submit" disabled={createProject.isPending}>
              {createProject.isPending ? "Adding..." : "Add project"}
            </Button>
          </form>
        </CardContent>
      </Card>

      {isLoading && <Skeleton className="h-32 w-full" />}
      {isError && (
        <p role="alert" className="flex items-center gap-3 text-sm text-destructive">
          Could not load projects.
          <Button size="sm" variant="outline" disabled={isFetching} onClick={() => refetch()}>
            {isFetching ? "Retrying..." : "Retry"}
          </Button>
        </p>
      )}

      {projects && projects.length === 0 && (
        <p className="text-sm text-muted-foreground">
          No portfolio projects yet. Complete a mission or add one manually above.
        </p>
      )}

      {projects && projects.length > 0 && (
        <div className="grid gap-3 sm:grid-cols-2">
          {projects.map((project) => (
            <Card key={project.id}>
              <CardHeader>
                <CardTitle className="text-base">{project.title}</CardTitle>
              </CardHeader>
              <CardContent className="text-sm text-muted-foreground">{project.description}</CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
