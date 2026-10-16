"use client";

interface DiscoveryFiltersProps {
  search: string;
  category: string;
  sort: string;
  onSearchChange: (value: string) => void;
  onCategoryChange: (value: string) => void;
  onSortChange: (value: string) => void;
}

const CATEGORIES = [
  { value: "", label: "All categories" },
  { value: "github_repo", label: "GitHub Repos" },
  { value: "github_release", label: "GitHub Releases" },
  { value: "huggingface_model", label: "Hugging Face Models" },
  { value: "research_paper", label: "Research Papers" },
  { value: "hacker_news", label: "Hacker News" },
];

export function DiscoveryFilters({
  search,
  category,
  sort,
  onSearchChange,
  onCategoryChange,
  onSortChange,
}: DiscoveryFiltersProps) {
  return (
    <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
      <input
        type="search"
        aria-label="Search discoveries"
        placeholder="Search discoveries..."
        value={search}
        onChange={(event) => onSearchChange(event.target.value)}
        className="h-9 w-full rounded-md border border-input bg-transparent px-3 text-sm shadow-xs sm:max-w-xs"
      />
      <label className="flex items-center gap-2 text-sm">
        Category
        <select
          aria-label="Category"
          value={category}
          onChange={(event) => onCategoryChange(event.target.value)}
          className="h-9 rounded-md border border-input bg-transparent px-2 text-sm"
        >
          {CATEGORIES.map((item) => (
            <option key={item.value} value={item.value}>
              {item.label}
            </option>
          ))}
        </select>
      </label>
      <label className="flex items-center gap-2 text-sm">
        Sort
        <select
          aria-label="Sort"
          value={sort}
          onChange={(event) => onSortChange(event.target.value)}
          className="h-9 rounded-md border border-input bg-transparent px-2 text-sm"
        >
          <option value="score">Relevance score</option>
          <option value="date">Most recent</option>
        </select>
      </label>
    </div>
  );
}
