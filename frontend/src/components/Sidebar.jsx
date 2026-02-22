import FilterPanel from "./FilterPanel.jsx";
import ProgressBar from "./ProgressBar.jsx";
import { Radar, Play, Loader2 } from "lucide-react";

export default function Sidebar({
  platforms,
  selectedPlatforms,
  setSelectedPlatforms,
  minFollowers,
  setMinFollowers,
  minAvgViews,
  setMinAvgViews,
  emailRequired,
  setEmailRequired,
  onSearch,
  isRunning,
  status,
  progress,
  resultCount,
}) {
  return (
    <aside className="flex w-80 shrink-0 flex-col border-r border-zinc-200 bg-white">
      {/* Brand */}
      <div className="flex items-center gap-2 border-b border-zinc-200 px-5 py-4">
        <Radar className="h-6 w-6 text-accent-500" />
        <span className="text-sm font-bold tracking-tight text-zinc-800">
          Discovery Tool
        </span>
      </div>

      {/* Scrollable filter area */}
      <div className="flex-1 overflow-y-auto px-5 py-5">
        <FilterPanel
          platforms={platforms}
          selectedPlatforms={selectedPlatforms}
          setSelectedPlatforms={setSelectedPlatforms}
          minFollowers={minFollowers}
          setMinFollowers={setMinFollowers}
          minAvgViews={minAvgViews}
          setMinAvgViews={setMinAvgViews}
          emailRequired={emailRequired}
          setEmailRequired={setEmailRequired}
        />
      </div>

      {/* Bottom actions */}
      <div className="border-t border-zinc-200 p-5 space-y-3">
        {(status === "running" || status === "completed" || status === "failed") && (
          <ProgressBar
            status={status}
            progress={progress}
            resultCount={resultCount}
          />
        )}

        <button
          onClick={onSearch}
          disabled={isRunning || selectedPlatforms.length === 0}
          className="flex w-full cursor-pointer items-center justify-center gap-2 rounded-lg bg-accent-600 px-4 py-2.5 text-sm font-medium text-white transition hover:bg-accent-700 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {isRunning ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Searching...
            </>
          ) : (
            <>
              <Play className="h-4 w-4" />
              Run Search
            </>
          )}
        </button>
      </div>
    </aside>
  );
}
