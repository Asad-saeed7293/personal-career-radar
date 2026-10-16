import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiGet, apiPost } from "@/lib/api-client";
import type { DiscoveryListResponse, RefreshSummary } from "@/lib/types";

export interface DiscoveryFiltersState {
  category?: string;
  search?: string;
  sort?: string;
  page: number;
  pageSize: number;
}

export function useDiscoveries(filters: DiscoveryFiltersState) {
  return useQuery({
    queryKey: ["discoveries", filters],
    queryFn: () =>
      apiGet<DiscoveryListResponse>("/discoveries", {
        page: filters.page,
        page_size: filters.pageSize,
        ...(filters.category ? { category: filters.category } : {}),
        ...(filters.search ? { search: filters.search } : {}),
        ...(filters.sort ? { sort: filters.sort } : {}),
      }),
  });
}

export function useRefreshDiscoveries() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => apiPost<RefreshSummary>("/discoveries/refresh"),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["discoveries"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-metrics"] });
    },
  });
}
