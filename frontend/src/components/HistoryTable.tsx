import type { HistoryItem } from "../types";
import { resolveMediaUrl } from "../services/api";
import { VERDICT_BADGE_CLASS, verdictOf } from "../utils/verdict";

interface HistoryTableProps {
  items: HistoryItem[];
  onDelete: (id: string) => void;
}

export function HistoryTable({ items, onDelete }: HistoryTableProps) {
  return (
    <div className="panel overflow-hidden">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-border">
              {["", "Filename", "Verdict", "AI %", "Confidence", "Model", "Date", ""].map((h, i) => (
                <th key={i} className="text-left px-4 py-3 label-caps font-medium">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id} className="border-b border-border/60 last:border-0 hover:bg-white/[0.02] transition-colors">
                <td className="px-4 py-2.5">
                  {item.thumbnail_url ? (
                    <img
                      src={resolveMediaUrl(item.thumbnail_url)}
                      alt=""
                      className="w-11 h-11 object-cover rounded-lg border border-border"
                    />
                  ) : (
                    <div className="w-11 h-11 rounded-lg bg-bg-elevated border border-border" />
                  )}
                </td>
                <td className="px-4 py-2.5 max-w-[220px] truncate text-slate-300">{item.original_filename}</td>
                <td className="px-4 py-2.5">
                  <span className={`badge ${VERDICT_BADGE_CLASS[verdictOf(item.verdict)]} py-0.5 px-2.5 text-xs`}>
                    {item.verdict}
                  </span>
                </td>
                <td className="px-4 py-2.5 font-mono text-slate-300">{Math.round(item.ai_probability * 100)}%</td>
                <td className="px-4 py-2.5 font-mono text-slate-300">{Math.round(item.confidence * 100)}%</td>
                <td className="px-4 py-2.5 font-mono text-xs text-slate-500 max-w-[180px] truncate">{item.model_used}</td>
                <td className="px-4 py-2.5 text-slate-500 whitespace-nowrap">{new Date(item.created_at).toLocaleString()}</td>
                <td className="px-4 py-2.5">
                  <button
                    onClick={() => onDelete(item.id)}
                    className="text-ai/80 hover:text-ai text-xs font-medium hover:underline underline-offset-2"
                  >
                    Delete
                  </button>
                </td>
              </tr>
            ))}
            {items.length === 0 && (
              <tr>
                <td colSpan={8} className="px-4 py-14 text-center text-slate-500">
                  No detections yet &mdash; run one from the Detect tab.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
