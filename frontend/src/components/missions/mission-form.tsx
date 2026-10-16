"use client";

import { useState, type FormEvent } from "react";

import { Button } from "@/components/ui/button";
import { Dialog, DialogContent, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog";
import { Input } from "@/components/ui/input";
import { useCreateMission } from "@/hooks/use-missions";

export function MissionForm() {
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState("");
  const [objective, setObjective] = useState("");
  const [useCase, setUseCase] = useState("");
  const createMission = useCreateMission();

  const handleSubmit = (event: FormEvent) => {
    event.preventDefault();
    createMission.mutate(
      { title, objective, use_case: useCase },
      {
        onSuccess: () => {
          setOpen(false);
          setTitle("");
          setObjective("");
          setUseCase("");
        },
      },
    );
  };

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={<Button variant="outline" />}>New mission</DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>Create a mission</DialogTitle>
        </DialogHeader>
        <form onSubmit={handleSubmit} className="flex flex-col gap-3">
          <label className="flex flex-col gap-1 text-sm">
            Title
            <Input value={title} onChange={(event) => setTitle(event.target.value)} required />
          </label>
          <label className="flex flex-col gap-1 text-sm">
            Objective
            <Input value={objective} onChange={(event) => setObjective(event.target.value)} required />
          </label>
          <label className="flex flex-col gap-1 text-sm">
            Use case
            <Input value={useCase} onChange={(event) => setUseCase(event.target.value)} required />
          </label>
          <Button type="submit" disabled={createMission.isPending}>
            {createMission.isPending ? "Creating..." : "Create mission"}
          </Button>
        </form>
      </DialogContent>
    </Dialog>
  );
}
