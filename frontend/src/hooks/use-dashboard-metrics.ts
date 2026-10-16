import { useQuery } from "@tanstack/react-query";

import { apiGet } from "@/lib/api-client";
import type { DashboardMetrics } from "@/lib/types";

export function useDashboardMetrics() {
  return useQuery({
    queryKey: ["dashboard-metrics"],
    queryFn: () => apiGet<DashboardMetrics>("/dashboard/metrics"),
  });
}
