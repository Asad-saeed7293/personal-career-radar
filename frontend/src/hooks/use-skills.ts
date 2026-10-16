import { useQuery } from "@tanstack/react-query";

import { apiGet } from "@/lib/api-client";
import type { RoadmapResponse, Skill } from "@/lib/types";

export function useSkills() {
  return useQuery({
    queryKey: ["skills"],
    queryFn: () => apiGet<Skill[]>("/skills"),
  });
}

export function useRoadmap() {
  return useQuery({
    queryKey: ["skills", "roadmap"],
    queryFn: () => apiGet<RoadmapResponse>("/skills/roadmap"),
  });
}
