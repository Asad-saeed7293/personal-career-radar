import { Suspense } from "react";

import DiscoveriesView from "@/app/discoveries/discoveries-view";

export const instant = false;

async function DiscoveriesContent({
  searchParams,
}: {
  searchParams: Promise<{ category?: string; domain?: string }>;
}) {
  const params = await searchParams;
  const domain = params.domain === "bi" || params.domain === "ai" ? params.domain : undefined;

  return <DiscoveriesView initialCategory={params.category} initialDomain={domain} />;
}

export default function DiscoveriesPage({
  searchParams,
}: {
  searchParams: Promise<{ category?: string; domain?: string }>;
}) {
  return (
    <Suspense fallback={<p className="text-sm text-muted-foreground">Loading career radar...</p>}>
      <DiscoveriesContent searchParams={searchParams} />
    </Suspense>
  );
}
