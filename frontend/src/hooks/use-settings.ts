import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiGet, apiPut } from "@/lib/api-client";
import { apiPost } from "@/lib/api-client";
import type { AIProviderHealth, AppSettings, CareerInterest, SchedulerRun } from "@/lib/types";

export type SettingsUpdatePayload = Partial<
  Pick<
    AppSettings,
    | "scheduler_hour"
    | "scheduler_minute"
    | "enabled_source_slugs"
    | "provider"
    | "model"
    | "endpoint"
    | "career_interests"
    | "daily_time_budget_minutes"
  > & { career_interests?: CareerInterest[]; api_key?: string; remove_api_key?: boolean }
>;

export function useSettings() {
  return useQuery({
    queryKey: ["settings"],
    queryFn: () => apiGet<AppSettings>("/settings"),
  });
}

export function useUpdateSettings() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: SettingsUpdatePayload) => apiPut<AppSettings>("/settings", payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["settings"] }),
  });
}

export function useCheckAIProvider() {
  return useMutation({
    mutationFn: () => apiPost<AIProviderHealth>("/settings/ai/health"),
  });
}

export function useSchedulerRuns() {
  return useQuery({
    queryKey: ["settings", "scheduler-runs"],
    queryFn: () => apiGet<SchedulerRun[]>("/settings/scheduler-runs"),
  });
}
