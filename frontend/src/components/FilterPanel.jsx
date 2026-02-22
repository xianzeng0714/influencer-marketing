import { Users, Eye, Mail } from "lucide-react";

export default function FilterPanel({
  platforms,
  selectedPlatforms,
  setSelectedPlatforms,
  minFollowers,
  setMinFollowers,
  minAvgViews,
  setMinAvgViews,
  emailRequired,
  setEmailRequired,
}) {
  const togglePlatform = (value) => {
    setSelectedPlatforms((prev) =>
      prev.includes(value)
        ? prev.filter((p) => p !== value)
        : [...prev, value],
    );
  };

  const toggleAll = () => {
    if (selectedPlatforms.length === platforms.length) {
      setSelectedPlatforms([]);
    } else {
      setSelectedPlatforms(platforms.map((p) => p.value));
    }
  };

  return (
    <div className="space-y-6">
      {/* Platforms */}
      <fieldset>
        <legend className="mb-2 text-xs font-semibold uppercase tracking-wider text-zinc-400">
          Platforms
        </legend>

        <label className="mb-2 flex cursor-pointer items-center gap-2 text-sm text-zinc-600">
          <input
            type="checkbox"
            checked={selectedPlatforms.length === platforms.length}
            onChange={toggleAll}
            className="accent-accent-600 h-4 w-4 rounded"
          />
          Select all
        </label>

        <div className="space-y-1.5 pl-1">
          {platforms.map((p) => (
            <label
              key={p.value}
              className="flex cursor-pointer items-center gap-2 text-sm text-zinc-700"
            >
              <input
                type="checkbox"
                checked={selectedPlatforms.includes(p.value)}
                onChange={() => togglePlatform(p.value)}
                className="accent-accent-600 h-4 w-4 rounded"
              />
              {p.label}
            </label>
          ))}
        </div>
      </fieldset>

      {/* Min Followers */}
      <div>
        <label className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-400">
          <Users className="h-3.5 w-3.5" />
          Min Followers
        </label>
        <input
          type="number"
          min={0}
          placeholder="e.g. 10000"
          value={minFollowers}
          onChange={(e) => setMinFollowers(e.target.value)}
          className="w-full rounded-lg border border-zinc-300 bg-zinc-50 px-3 py-2 text-sm text-zinc-800 placeholder:text-zinc-400 focus:border-accent-500 focus:ring-1 focus:ring-accent-500 focus:outline-none"
        />
      </div>

      {/* Min Avg Views */}
      <div>
        <label className="mb-1.5 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-400">
          <Eye className="h-3.5 w-3.5" />
          Min Avg Views (Last 10)
        </label>
        <input
          type="number"
          min={0}
          placeholder="e.g. 5000"
          value={minAvgViews}
          onChange={(e) => setMinAvgViews(e.target.value)}
          className="w-full rounded-lg border border-zinc-300 bg-zinc-50 px-3 py-2 text-sm text-zinc-800 placeholder:text-zinc-400 focus:border-accent-500 focus:ring-1 focus:ring-accent-500 focus:outline-none"
        />
      </div>

      {/* Email Required */}
      <div className="flex items-center justify-between">
        <label className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-zinc-400">
          <Mail className="h-3.5 w-3.5" />
          Email Required
        </label>
        <button
          type="button"
          role="switch"
          aria-checked={emailRequired}
          onClick={() => setEmailRequired((v) => !v)}
          className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer rounded-full border-2 border-transparent transition-colors ${emailRequired ? "bg-accent-600" : "bg-zinc-300"}`}
        >
          <span
            className={`pointer-events-none inline-block h-5 w-5 rounded-full bg-white shadow ring-0 transition-transform ${emailRequired ? "translate-x-5" : "translate-x-0"}`}
          />
        </button>
      </div>
    </div>
  );
}
