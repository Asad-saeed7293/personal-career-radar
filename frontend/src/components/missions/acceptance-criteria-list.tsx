"use client";

import { useSetAcceptanceCriterion } from "@/hooks/use-missions";
import type { AcceptanceCriterion } from "@/lib/types";

export function AcceptanceCriteriaList({
  missionId,
  criteria,
}: {
  missionId: number;
  criteria: AcceptanceCriterion[];
}) {
  const setCriterion = useSetAcceptanceCriterion();

  if (criteria.length === 0) {
    return <p className="text-sm text-muted-foreground">No acceptance criteria defined.</p>;
  }

  return (
    <ul className="flex flex-col gap-2">
      {criteria.map((criterion) => (
        <li key={criterion.id} className="flex items-center gap-2 text-sm">
          <input
            type="checkbox"
            aria-label={criterion.description}
            checked={criterion.is_met}
            onChange={(event) =>
              setCriterion.mutate({ missionId, criterionId: criterion.id, isMet: event.target.checked })
            }
          />
          <span className={criterion.is_met ? "text-muted-foreground line-through" : ""}>
            {criterion.description}
          </span>
        </li>
      ))}
    </ul>
  );
}
