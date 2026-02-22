import { CheckCircle2, AlertCircle, Loader2 } from "lucide-react";

export default function ProgressBar({ status, progress, resultCount }) {
  const isRunning = status === "running";
  const isDone = status === "completed";
  const isFailed = status === "failed";

  // Try to parse progress strings like "Enriching Youtube... 8/15" into a %.
  // When no fraction is found we show an indeterminate (pulsing) bar instead.
  let pct = null;
  if (isRunning) {
    const match = progress.match(/(\d+)\/(\d+)/);
    if (match) {
      pct = Math.round((Number(match[1]) / Number(match[2])) * 100);
    }
  }
  if (isDone) pct = 100;

  const indeterminate = isRunning && pct == null;

  return (
    <div className="space-y-1.5">
      {/* Bar */}
      <div className="h-2 w-full overflow-hidden rounded-full bg-zinc-200">
        <div
          className={`h-full rounded-full transition-all duration-500 ${
            isFailed
              ? "bg-red-500"
              : isDone
                ? "bg-emerald-500"
                : "bg-accent-500"
          } ${indeterminate ? "animate-pulse" : ""}`}
          style={{ width: indeterminate ? "60%" : `${pct ?? 0}%` }}
        />
      </div>

      {/* Label */}
      <div className="flex items-center gap-1.5 text-xs text-zinc-500">
        {isRunning && <Loader2 className="h-3 w-3 animate-spin" />}
        {isDone && <CheckCircle2 className="h-3 w-3 text-emerald-500" />}
        {isFailed && <AlertCircle className="h-3 w-3 text-red-500" />}
        <span className="truncate">{progress}</span>
        {isRunning && resultCount > 0 && (
          <span className="ml-auto shrink-0 font-medium">{resultCount} found</span>
        )}
      </div>
    </div>
  );
}
