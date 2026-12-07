"use client";

interface DiscoveryFiltersProps {
  search: string;
  category: string;
  sort: string;
  sourceSlug: string;
  minScore: number;
  bookmarkedOnly: boolean;
  unreadOnly: boolean;
  includeDismissed: boolean;
  sources: string[];
  onSearchChange: (value: string) => void;
  onCategoryChange: (value: string) => void;
  onSortChange: (value: string) => void;
  onSourceChange: (value: string) => void;
  onMinScoreChange: (value: number) => void;
  onBookmarkedChange: (value: boolean) => void;
  onUnreadChange: (value: boolean) => void;
  onIncludeDismissedChange: (value: boolean) => void;
}

const CATEGORIES = [
  { value: "", label: "All categories" },
  { value: "github_resources", label: "GitHub Repositories & Releases" },
  { value: "content_resources", label: "Blogs, Podcasts & Research" },
  { value: "github_repo", label: "GitHub Repos" },
  { value: "github_release", label: "GitHub Releases" },
  { value: "podcast_episode", label: "Podcast Episodes" },
  { value: "huggingface_model", label: "Hugging Face Models" },
  { value: "research_paper", label: "Research Papers" },
  { value: "hacker_news", label: "Hacker News" },
  { value: "engineering_blog", label: "Engineering Blogs" },
];

export function DiscoveryFilters({
  search,
  category,
  sort,
  sourceSlug,
  minScore,
  bookmarkedOnly,
  unreadOnly,
  includeDismissed,
  sources,
  onSearchChange,
  onCategoryChange,
  onSortChange,
  onSourceChange,
  onMinScoreChange,
  onBookmarkedChange,
  onUnreadChange,
  onIncludeDismissedChange,
}: DiscoveryFiltersProps) {
  return (
    <div className="flex flex-wrap items-end gap-3">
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
          <option value="career">Career relevance</option>
          <option value="score">Relevance score</option>
          <option value="date">Most recent</option>
        </select>
      </label>
      <label className="flex items-center gap-2 text-sm">
        Source
        <select
          aria-label="Source"
          value={sourceSlug}
          onChange={(event) => onSourceChange(event.target.value)}
          className="h-9 rounded-md border border-input bg-transparent px-2 text-sm"
        >
          <option value="">All sources</option>
          {sources.map((source) => (
            <option key={source} value={source}>
              {source.replace(/_/g, " ")}
            </option>
          ))}
        </select>
      </label>
      <label className="flex items-center gap-2 text-sm">
        Minimum score
        <select
          aria-label="Minimum score"
          value={minScore}
          onChange={(event) => onMinScoreChange(Number(event.target.value))}
          className="h-9 rounded-md border border-input bg-transparent px-2 text-sm"
        >
          <option value={0}>Any</option>
          <option value={50}>50+</option>
          <option value={70}>70+</option>
          <option value={85}>85+</option>
        </select>
      </label>
      <label className="flex h-9 items-center gap-2 text-sm">
        <input type="checkbox" checked={bookmarkedOnly} onChange={(event) => onBookmarkedChange(event.target.checked)} />
        Saved
      </label>
      <label className="flex h-9 items-center gap-2 text-sm">
        <input type="checkbox" checked={unreadOnly} onChange={(event) => onUnreadChange(event.target.checked)} />
        Unread
      </label>
      <label className="flex h-9 items-center gap-2 text-sm">
        <input type="checkbox" checked={includeDismissed} onChange={(event) => onIncludeDismissedChange(event.target.checked)} />
        Include dismissed
      </label>
    </div>
  );
}
