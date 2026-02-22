// API base path — in dev Vite proxies /api to the backend (see vite.config.js).
// In production (Docker) nginx handles the same proxy.
const BASE = "/api";

export async function fetchPlatforms() {
  const res = await fetch(`${BASE}/platforms`);
  if (!res.ok) throw new Error("Failed to fetch platforms");
  return res.json();
}

export async function startSearch(params) {
  const res = await fetch(`${BASE}/search`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(params),
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || "Search request failed");
  }
  return res.json();
}

export async function getStatus(jobId) {
  const res = await fetch(`${BASE}/status/${jobId}`);
  if (!res.ok) throw new Error("Failed to fetch status");
  return res.json();
}

export async function getResults(jobId) {
  const res = await fetch(`${BASE}/results/${jobId}`);
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || "Failed to fetch results");
  }
  return res.json();
}

export function getExportUrl(jobId) {
  return `${BASE}/export/${jobId}`;
}
