import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { Discovery } from "@/lib/types";

export function DiscoveryCard({ discovery }: { discovery: Discovery }) {
  return (
    <Card>
      <CardHeader className="flex flex-row items-start justify-between gap-2">
        <div>
          <CardTitle className="text-base">
            <a href={discovery.url} target="_blank" rel="noreferrer" className="hover:underline">
              {discovery.title}
            </a>
          </CardTitle>
          <div className="mt-1 flex flex-wrap gap-2">
            <Badge variant="secondary">{discovery.category.replace(/_/g, " ")}</Badge>
            <Badge variant="outline">{discovery.implementation_potential} potential</Badge>
          </div>
        </div>
        <span className="text-sm font-semibold tabular-nums">{Math.round(discovery.relevance_score)}</span>
      </CardHeader>
      <CardContent>
        <p className="text-sm text-muted-foreground">{discovery.summary}</p>
      </CardContent>
    </Card>
  );
}
