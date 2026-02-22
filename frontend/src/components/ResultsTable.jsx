import { useMemo, useState } from "react";
import {
  ArrowUpDown,
  ArrowUp,
  ArrowDown,
  ChevronLeft,
  ChevronRight,
  Search,
  ExternalLink,
} from "lucide-react";

const PAGE_SIZE = 25;

const COLUMNS = [
  { key: "name", label: "Name" },
  { key: "platform", label: "Platform" },
  { key: "account_name", label: "Handle" },
  { key: "follower_count", label: "Followers", numeric: true },
  { key: "avg_views_last_10", label: "Avg Views", numeric: true },
  { key: "email", label: "Email" },
  { key: "account_link", label: "Profile URL" },
];

/** Format a large number for display: 1234567 → "1.2M", 45000 → "45.0K". */
function fmtNumber(n) {
  if (n == null) return "-";
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`;
  return n.toLocaleString();
}

/** Tailwind classes for each platform badge. Falls back to neutral grey. */
function platformColor(p) {
  const colors = {
    youtube: "bg-red-100 text-red-700",
    tiktok: "bg-zinc-800 text-white",
    instagram: "bg-pink-100 text-pink-700",
    twitter: "bg-sky-100 text-sky-700",
    linkedin: "bg-blue-100 text-blue-700",
  };
  return colors[p] || "bg-zinc-100 text-zinc-600";
}

/** Build a stable React key from a result row. */
function rowKey(row, index) {
  return row.account_link || `${row.platform}-${row.account_name}-${index}`;
}

export default function ResultsTable({ results }) {
  const [query, setQuery] = useState("");
  const [sortKey, setSortKey] = useState(null);
  const [sortDir, setSortDir] = useState("asc");
  const [page, setPage] = useState(0);

  const toggleSort = (key) => {
    if (sortKey === key) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortKey(key);
      setSortDir("asc");
    }
    setPage(0);
  };

  const filtered = useMemo(() => {
    if (!query) return results;
    const q = query.toLowerCase();
    return results.filter(
      (r) =>
        r.name?.toLowerCase().includes(q) ||
        r.account_name?.toLowerCase().includes(q) ||
        r.email?.toLowerCase().includes(q) ||
        r.platform?.toLowerCase().includes(q),
    );
  }, [results, query]);

  const sorted = useMemo(() => {
    if (!sortKey) return filtered;
    const col = COLUMNS.find((c) => c.key === sortKey);
    return [...filtered].sort((a, b) => {
      let va = a[sortKey];
      let vb = b[sortKey];
      if (col?.numeric) {
        va = va ?? -1;
        vb = vb ?? -1;
        return sortDir === "asc" ? va - vb : vb - va;
      }
      va = (va ?? "").toString().toLowerCase();
      vb = (vb ?? "").toString().toLowerCase();
      const cmp = va.localeCompare(vb);
      return sortDir === "asc" ? cmp : -cmp;
    });
  }, [filtered, sortKey, sortDir]);

  const totalPages = Math.max(1, Math.ceil(sorted.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages - 1);
  const pageData = sorted.slice(safePage * PAGE_SIZE, (safePage + 1) * PAGE_SIZE);

  if (results.length === 0) {
    return (
      <p className="py-20 text-center text-sm text-zinc-400">
        Search completed but no influencers matched your filters.
      </p>
    );
  }

  return (
    <div className="space-y-4">
      {/* Search box */}
      <div className="relative max-w-xs">
        <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-zinc-400" aria-hidden="true" />
        <input
          type="text"
          aria-label="Filter results"
          placeholder="Filter results..."
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setPage(0);
          }}
          className="w-full rounded-lg border border-zinc-300 bg-white py-2 pl-9 pr-3 text-sm placeholder:text-zinc-400 focus:border-accent-500 focus:ring-1 focus:ring-accent-500 focus:outline-none"
        />
      </div>

      {/* Table */}
      <div className="overflow-x-auto rounded-lg border border-zinc-200">
        <table className="w-full text-left text-sm">
          <thead className="border-b border-zinc-200 bg-zinc-50">
            <tr>
              {COLUMNS.map((col) => (
                <th
                  key={col.key}
                  tabIndex={0}
                  role="columnheader"
                  aria-sort={sortKey === col.key ? (sortDir === "asc" ? "ascending" : "descending") : "none"}
                  onClick={() => toggleSort(col.key)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" || e.key === " ") {
                      e.preventDefault();
                      toggleSort(col.key);
                    }
                  }}
                  className="cursor-pointer select-none whitespace-nowrap px-4 py-3 font-medium text-zinc-500 hover:text-zinc-700"
                >
                  <span className="inline-flex items-center gap-1">
                    {col.label}
                    {sortKey === col.key ? (
                      sortDir === "asc" ? (
                        <ArrowUp className="h-3 w-3" />
                      ) : (
                        <ArrowDown className="h-3 w-3" />
                      )
                    ) : (
                      <ArrowUpDown className="h-3 w-3 opacity-30" />
                    )}
                  </span>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-zinc-100">
            {pageData.map((row, i) => (
              <tr key={rowKey(row, i)} className="hover:bg-zinc-50/60">
                <td className="whitespace-nowrap px-4 py-3 font-medium text-zinc-800">
                  {row.name || "-"}
                </td>
                <td className="px-4 py-3">
                  <span
                    className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${platformColor(row.platform)}`}
                  >
                    {row.platform}
                  </span>
                </td>
                <td className="whitespace-nowrap px-4 py-3 text-zinc-600">
                  {row.account_name || "-"}
                </td>
                <td className="whitespace-nowrap px-4 py-3 text-zinc-600">
                  {fmtNumber(row.follower_count)}
                </td>
                <td className="whitespace-nowrap px-4 py-3 text-zinc-600">
                  {fmtNumber(row.avg_views_last_10)}
                </td>
                <td className="max-w-[200px] truncate px-4 py-3 text-zinc-600">
                  {row.email ? (
                    <a
                      href={`mailto:${row.email}`}
                      className="text-accent-600 hover:underline"
                    >
                      {row.email}
                    </a>
                  ) : (
                    <span className="text-zinc-300">-</span>
                  )}
                </td>
                <td className="whitespace-nowrap px-4 py-3">
                  {row.account_link ? (
                    <a
                      href={row.account_link}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex items-center gap-1 text-accent-600 hover:underline"
                    >
                      Link
                      <ExternalLink className="h-3 w-3" aria-hidden="true" />
                    </a>
                  ) : (
                    "-"
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {/* Pagination */}
      {totalPages > 1 && (
        <div className="flex items-center justify-between text-sm text-zinc-500">
          <span>
            Showing {safePage * PAGE_SIZE + 1}
            {"-"}
            {Math.min((safePage + 1) * PAGE_SIZE, sorted.length)} of{" "}
            {sorted.length}
          </span>
          <div className="flex items-center gap-1">
            <button
              aria-label="Previous page"
              onClick={() => setPage((p) => Math.max(0, p - 1))}
              disabled={safePage === 0}
              className="rounded-md p-1.5 hover:bg-zinc-100 disabled:opacity-30"
            >
              <ChevronLeft className="h-4 w-4" />
            </button>
            {Array.from({ length: totalPages }, (_, i) => (
              <button
                key={i}
                aria-label={`Page ${i + 1}`}
                aria-current={i === safePage ? "page" : undefined}
                onClick={() => setPage(i)}
                className={`min-w-[2rem] rounded-md px-2 py-1 ${
                  i === safePage
                    ? "bg-accent-600 text-white"
                    : "hover:bg-zinc-100"
                }`}
              >
                {i + 1}
              </button>
            ))}
            <button
              aria-label="Next page"
              onClick={() => setPage((p) => Math.min(totalPages - 1, p + 1))}
              disabled={safePage >= totalPages - 1}
              className="rounded-md p-1.5 hover:bg-zinc-100 disabled:opacity-30"
            >
              <ChevronRight className="h-4 w-4" />
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
