import { Download } from "lucide-react";
import { getExportUrl } from "../api.js";

export default function ExportButton({ jobId }) {
  return (
    <a
      href={getExportUrl(jobId)}
      download
      className="inline-flex items-center gap-1.5 rounded-lg border border-zinc-300 bg-white px-3 py-1.5 text-sm font-medium text-zinc-700 shadow-xs transition hover:bg-zinc-50"
    >
      <Download className="h-4 w-4" />
      Export .xlsx
    </a>
  );
}
