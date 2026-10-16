import { useQuery } from "@tanstack/react-query";

import { apiGet } from "@/lib/api-client";
import type { SourceRun } from "@/lib/types";

export function useSourceRuns() {
  return useQuery({
    queryKey: ["source-runs"],
    queryFn: () => apiGet<SourceRun[]>("/source-runs"),
  });
}
