"use client";

import { useState } from "react";

import { DiscoveryCard } from "@/components/discoveries/discovery-card";
import { DiscoveryFilters } from "@/components/discoveries/discovery-filters";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { useDiscoveries, useRefreshDiscoveries } from "@/hooks/use-discoveries";

const PAGE_SIZE = 20;

export default function DiscoveriesPage() {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [sort, setSort] = useState("score");
  const [page, setPage] = useState(1);

  const { data, isLoading, isError } = useDiscoveries({ search, category, sort, page, pageSize: PAGE_SIZE });
  const refresh = useRefreshDiscoveries();

  const totalPages = data ? Math.max(1, Math.ceil(data.total / PAGE_SIZE)) : 1;

  return (
    <div className="flex flex-col gap-6">
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold">Discoveries</h1>
        <Button onClick={() => refresh.mutate()} disabled={refresh.isPending}>
          {refresh.isPending ? "Refreshing..." : "Refresh now"}
        </Button>
      </div>

      <DiscoveryFilters
        search={search}
        category={category}
        sort={sort}
        onSearchChange={(value) => {
          setSearch(value);
          setPage(1);
        }}
        onCategoryChange={(value) => {
          setCategory(value);
          setPage(1);
        }}
        onSortChange={(value) => {
          setSort(value);
          setPage(1);
        }}
      />

      {isLoading && (
        <div className="grid gap-3">
          {Array.from({ length: 4 }).map((_, index) => (
            <Skeleton key={index} className="h-24 w-full" />
          ))}
        </div>
      )}

      {isError && (
        <p className="text-sm text-destructive">Could not load discoveries. Check that the backend is running.</p>
      )}

      {!isLoading && !isError && data?.items.length === 0 && (
        <p className="text-sm text-muted-foreground">
          No discoveries yet — run a refresh to collect the latest AI developments.
        </p>
      )}

      {!isLoading && !isError && data && data.items.length > 0 && (
        <div className="grid gap-3">
          {data.items.map((discovery) => (
            <DiscoveryCard key={discovery.id} discovery={discovery} />
          ))}
        </div>
      )}

      {data && data.total > PAGE_SIZE && (
        <div className="flex items-center justify-between">
          <Button variant="outline" disabled={page <= 1} onClick={() => setPage((current) => current - 1)}>
            Previous
          </Button>
          <span className="text-sm text-muted-foreground">
            Page {page} of {totalPages}
          </span>
          <Button variant="outline" disabled={page >= totalPages} onClick={() => setPage((current) => current + 1)}>
            Next
          </Button>
        </div>
      )}
    </div>
  );
}
