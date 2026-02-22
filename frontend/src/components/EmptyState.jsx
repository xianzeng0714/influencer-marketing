import { SearchX } from "lucide-react";

export default function EmptyState() {
  return (
    <div className="flex flex-col items-center justify-center py-32 text-center">
      <SearchX className="mb-4 h-12 w-12 text-zinc-300" strokeWidth={1.5} />
      <h2 className="text-lg font-semibold text-zinc-600">No results yet</h2>
      <p className="mt-1 max-w-sm text-sm text-zinc-400">
        Configure your search filters in the sidebar and click{" "}
        <span className="font-medium text-accent-600">Run Search</span> to
        discover influencers across social platforms.
      </p>
    </div>
  );
}
