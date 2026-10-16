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
  return useMutation({
    mutationFn: () => apiPost<Briefing>("/briefings/generate"),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["briefing"] }),
  });
}
