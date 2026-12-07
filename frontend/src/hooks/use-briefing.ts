import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiGet, apiPost } from "@/lib/api-client";
import type { Briefing } from "@/lib/types";

export function useLatestBriefing() {
  return useQuery({
    queryKey: ["briefing", "latest"],
    queryFn: () => apiGet<Briefing>("/briefings/latest"),
    retry: false,
  });
}

export function useGenerateBriefing() {
  const queryClient = useQueryClient();
  return useMutation<Briefing, Error, boolean>({
    mutationFn: (force) => apiPost<Briefing>(`/briefings/generate${force ? "?force=true" : ""}`),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["briefing"] }),
  });
}
