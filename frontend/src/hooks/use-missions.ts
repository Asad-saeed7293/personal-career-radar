import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";

import { apiGet, apiPost } from "@/lib/api-client";
import type { Mission, MissionCreatePayload } from "@/lib/types";

export function useMissions() {
  return useQuery({
    queryKey: ["missions"],
    queryFn: () => apiGet<Mission[]>("/missions"),
  });
}

export function useMission(missionId: number) {
  return useQuery({
    queryKey: ["missions", missionId],
    queryFn: () => apiGet<Mission>(`/missions/${missionId}`),
    enabled: Number.isFinite(missionId),
  });
}

export function useCreateMission() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: MissionCreatePayload) => apiPost<Mission>("/missions", payload),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["missions"] }),
  });
}

export function useCreateMissionFromDiscovery() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (discoveryId: number) =>
      apiPost<Mission>(`/missions/from-discovery/${discoveryId}`, { size: "normal" }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["missions"] }),
  });
}

export function useUpdateMissionStatus() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      missionId,
      status,
      completionNotes,
    }: {
      missionId: number;
      status: string;
      completionNotes?: string;
    }) => apiPost<Mission>(`/missions/${missionId}/status`, { status, completion_notes: completionNotes }),
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({ queryKey: ["missions"] });
      queryClient.invalidateQueries({ queryKey: ["missions", variables.missionId] });
    },
  });
}

export function useSetAcceptanceCriterion() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({
      missionId,
      criterionId,
      isMet,
    }: {
      missionId: number;
      criterionId: number;
      isMet: boolean;
    }) => apiPost<Mission>(`/missions/${missionId}/criteria/${criterionId}`, { is_met: isMet }),
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({ queryKey: ["missions", variables.missionId] });
    },
  });
}
