import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiGet, apiPatch, apiPost } from "@/lib/api-client";
import type { Discovery, DiscoveryListResponse, RefreshSummary } from "@/lib/types";

export interface DiscoveryFiltersState {
  category?: string;
  domain?: "bi" | "ai";
  search?: string;
  sort?: string;
  sourceSlug?: string;
  minScore?: number;
  bookmarkedOnly?: boolean;
  unreadOnly?: boolean;
  includeDismissed?: boolean;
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
        ...(filters.domain ? { domain: filters.domain } : {}),
        ...(filters.search ? { search: filters.search } : {}),
        ...(filters.sort ? { sort: filters.sort } : {}),
        ...(filters.sourceSlug ? { source_slug: filters.sourceSlug } : {}),
        ...(filters.minScore !== undefined ? { min_score: filters.minScore } : {}),
        ...(filters.bookmarkedOnly ? { bookmarked_only: true } : {}),
        ...(filters.unreadOnly ? { unread_only: true } : {}),
        ...(filters.includeDismissed ? { include_dismissed: true } : {}),
      }),
  });
}

export function useUpdateDiscoveryState() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      discoveryId,
      isBookmarked,
      isRead,
      isDismissed,
    }: {
      discoveryId: number;
      isBookmarked?: boolean;
      isRead?: boolean;
      isDismissed?: boolean;
    }) =>
      apiPatch<Discovery>(`/discoveries/${discoveryId}/state`, {
        ...(isBookmarked !== undefined ? { is_bookmarked: isBookmarked } : {}),
        ...(isRead !== undefined ? { is_read: isRead } : {}),
        ...(isDismissed !== undefined ? { is_dismissed: isDismissed } : {}),
      }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["discoveries"] }),
  });
}

export function useRefreshDiscoveries() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => apiPost<RefreshSummary>("/discoveries/refresh"),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["discoveries"] });
      queryClient.invalidateQueries({ queryKey: ["dashboard-metrics"] });
      queryClient.invalidateQueries({ queryKey: ["source-runs"] });
    },
  });
}
