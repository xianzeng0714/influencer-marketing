import { useCallback, useEffect, useRef, useState } from "react";
import { fetchPlatforms, startSearch, getStatus, getResults } from "./api.js";
import Sidebar from "./components/Sidebar.jsx";
import ResultsTable from "./components/ResultsTable.jsx";
import EmptyState from "./components/EmptyState.jsx";
import ExportButton from "./components/ExportButton.jsx";
import { Search } from "lucide-react";

const MAX_RESULTS = 50;
const POLL_INTERVAL_MS = 2_000;
// Stop polling after this many consecutive network failures.
const MAX_POLL_ERRORS = 5;

export default function App() {
  const [platforms, setPlatforms] = useState([]);
  const [selectedPlatforms, setSelectedPlatforms] = useState([]);
  const [minFollowers, setMinFollowers] = useState("");
  const [minAvgViews, setMinAvgViews] = useState("");
  const [emailRequired, setEmailRequired] = useState(false);

  const [jobId, setJobId] = useState(null);
  const [status, setStatus] = useState("idle"); // idle | running | completed | failed
  const [progress, setProgress] = useState("");
  const [resultCount, setResultCount] = useState(0);
  const [results, setResults] = useState(null);
  const [error, setError] = useState(null);

  const pollRef = useRef(null);
  const pollErrorCount = useRef(0);

  // Fetch available platforms on mount
  useEffect(() => {
    fetchPlatforms()
      .then((data) => {
        setPlatforms(data);
        setSelectedPlatforms(data.map((p) => p.value));
      })
      .catch(() => {
        setError(
          "Could not connect to the backend. Make sure the API server is running on port 8000.",
        );
      });
  }, []);

  // Poll /api/status while a job is running
  useEffect(() => {
    if (status !== "running" || !jobId) return;

    pollErrorCount.current = 0;

    const poll = async () => {
      try {
        const s = await getStatus(jobId);
        pollErrorCount.current = 0; // reset on success
        setProgress(s.progress);
        setResultCount(s.result_count);

        if (s.status === "completed") {
          setStatus("completed");
          const data = await getResults(jobId);
          setResults(data);
        } else if (s.status === "failed") {
          setStatus("failed");
          setError(s.progress);
        }
      } catch (e) {
        pollErrorCount.current += 1;
        console.error("Poll error:", e);
        if (pollErrorCount.current >= MAX_POLL_ERRORS) {
          setStatus("failed");
          setError("Lost connection to the server. Please try again.");
        }
      }
    };

    poll();
    pollRef.current = setInterval(poll, POLL_INTERVAL_MS);
    return () => clearInterval(pollRef.current);
  }, [status, jobId]);

  const handleSearch = useCallback(async () => {
    setError(null);
    setResults(null);
    setStatus("running");
    setProgress("Starting...");
    setResultCount(0);

    try {
      const body = {
        platforms: selectedPlatforms,
        max_results: MAX_RESULTS,
        min_followers: minFollowers ? Number(minFollowers) : null,
        min_avg_views: minAvgViews ? Number(minAvgViews) : null,
        email_required: emailRequired,
      };
      const { job_id } = await startSearch(body);
      setJobId(job_id);
    } catch (e) {
      setStatus("failed");
      setError(e.message);
    }
  }, [selectedPlatforms, minFollowers, minAvgViews, emailRequired]);

  const isRunning = status === "running";

  return (
    <div className="flex h-screen overflow-hidden">
      <Sidebar
        platforms={platforms}
        selectedPlatforms={selectedPlatforms}
        setSelectedPlatforms={setSelectedPlatforms}
        minFollowers={minFollowers}
        setMinFollowers={setMinFollowers}
        minAvgViews={minAvgViews}
        setMinAvgViews={setMinAvgViews}
        emailRequired={emailRequired}
        setEmailRequired={setEmailRequired}
        onSearch={handleSearch}
        isRunning={isRunning}
        status={status}
        progress={progress}
        resultCount={resultCount}
      />

      <main className="flex-1 flex flex-col overflow-hidden">
        {/* Top bar */}
        <header className="flex items-center justify-between border-b border-zinc-200 bg-white px-6 py-4">
          <div className="flex items-center gap-2">
            <Search className="h-5 w-5 text-accent-500" aria-hidden="true" />
            <h1 className="text-lg font-semibold text-zinc-800">
              Influencer Discovery
            </h1>
            {results && (
              <span className="ml-2 rounded-full bg-accent-100 px-2.5 py-0.5 text-xs font-medium text-accent-700">
                {results.length} results
              </span>
            )}
          </div>
          {results && results.length > 0 && jobId && (
            <ExportButton jobId={jobId} />
          )}
        </header>

        {/* Content */}
        <div className="flex-1 overflow-auto p-6">
          {error && (
            <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {results ? (
            <ResultsTable results={results} />
          ) : (
            !isRunning && <EmptyState />
          )}
        </div>
      </main>
    </div>
  );
}
