import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiGet, apiPut } from "@/lib/api-client";
import type { AppSettings, SchedulerRun } from "@/lib/types";

export function useSettings() {
  return useQuery({
    queryKey: ["settings"],
    queryFn: () => apiGet<AppSettings>("/settings"),
  });
}

export function useUpdateSettings() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: Partial<Pick<AppSettings, "scheduler_hour" | "scheduler_minute" | "enabled_source_slugs">>) =>
      apiPut<AppSettings>("/settings", payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["settings"] }),
  });
}

export function useSchedulerRuns() {
  return useQuery({
    queryKey: ["settings", "scheduler-runs"],
    queryFn: () => apiGet<SchedulerRun[]>("/settings/scheduler-runs"),
  });
}
