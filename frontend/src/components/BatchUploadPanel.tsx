import { useCallback, useState } from "react";
import { batchDetectImages } from "../services/api";
import type { DetectionResponse } from "../types";
import { VERDICT_BADGE_CLASS, verdictOf } from "../utils/verdict";

function toCsv(results: DetectionResponse[]): string {
  const header = ["filename", "verdict", "ai_probability", "human_probability", "confidence", "model_used", "processing_time_ms"];
  const rows = results.map((r) => [
    r.original_filename,
    r.verdict,
    r.ai_probability.toString(),
    r.human_probability.toString(),
    r.confidence.toString(),
    r.model_used,
    r.processing_time_ms.toString(),
  ]);
  return [header, ...rows].map((row) => row.map((v) => `"${String(v).replace(/"/g, '""')}"`).join(",")).join("\n");
}

export function BatchUploadPanel() {
  const [files, setFiles] = useState<File[]>([]);
  const [results, setResults] = useState<DetectionResponse[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const onSubmit = useCallback(async () => {
    if (files.length === 0) return;
    setLoading(true);
    setError(null);
    try {
      const res = await batchDetectImages(files);
      setResults(res.results);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Batch detection failed.");
    } finally {
      setLoading(false);
    }
  }, [files]);

  const downloadCsv = useCallback(() => {
    const csv = toCsv(results);
    const blob = new Blob([csv], { type: "text/csv" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "batch_results.csv";
    a.click();
    URL.revokeObjectURL(url);
  }, [results]);

  return (
    <div className="panel p-5 space-y-4 animate-fade-up">
      <h3 className="label-caps">Batch Detection</h3>

      <label className="flex items-center justify-center gap-3 rounded-xl border border-dashed border-border bg-bg-elevated/60 px-4 py-6 cursor-pointer hover:border-accent/50 transition-colors">
        <input
          type="file"
          multiple
          accept="image/jpeg,image/png,image/webp,image/tiff"
          onChange={(e) => setFiles(Array.from(e.target.files ?? []))}
          className="hidden"
        />
        <span className="text-sm text-slate-400">
          {files.length > 0 ? (
            <span className="text-slate-200 font-medium">{files.length} file(s) selected</span>
          ) : (
            "Click to choose multiple images"
          )}
        </span>
      </label>

      <div className="flex gap-2">
        <button onClick={onSubmit} disabled={loading || files.length === 0} className="btn-primary">
          {loading ? "Processing…" : `Analyze ${files.length || ""} image(s)`}
        </button>
        {results.length > 0 && (
          <button onClick={downloadCsv} className="btn-ghost">
            Export CSV
          </button>
        )}
      </div>

      {error && <p className="text-ai text-sm">{error}</p>}

      {results.length > 0 && (
        <div className="overflow-x-auto rounded-xl border border-border">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border">
                {["Filename", "Verdict", "AI %", "Confidence"].map((h) => (
                  <th key={h} className="text-left px-3 py-2 label-caps font-medium">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {results.map((r) => (
                <tr key={r.id} className="border-b border-border/60 last:border-0">
                  <td className="px-3 py-2 truncate max-w-[200px] text-slate-300">{r.original_filename}</td>
                  <td className="px-3 py-2">
                    <span className={`badge ${VERDICT_BADGE_CLASS[verdictOf(r.verdict)]} py-0.5 px-2.5 text-xs`}>
                      {r.verdict}
                    </span>
                  </td>
                  <td className="px-3 py-2 font-mono text-slate-300">{Math.round(r.ai_probability * 100)}%</td>
                  <td className="px-3 py-2 font-mono text-slate-300">{Math.round(r.confidence * 100)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
