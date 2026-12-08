import { HistoryTable } from "../components/HistoryTable";
import { useHistory } from "../hooks/useHistory";

export function HistoryPage() {
  const { data, loading, error, page, setPage, remove } = useHistory(20);

  const totalPages = data ? Math.max(1, Math.ceil(data.total / data.page_size)) : 1;

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-10 space-y-6">
      <header className="space-y-2 animate-fade-up">
        <div className="label-caps">Local archive</div>
        <h1 className="font-display text-3xl font-semibold tracking-tight text-white">Detection History</h1>
        <p className="text-slate-400">Every past detection, stored locally in SQLite.</p>
      </header>

      {loading && (
        <div className="flex items-center gap-3 text-accent font-medium">
          <span className="w-4 h-4 rounded-full border-2 border-accent/30 border-t-accent animate-spin" />
          Loading&hellip;
        </div>
      )}
      {error && <div className="panel border-ai/30 px-4 py-3 text-ai text-sm">{error}</div>}

      {data && (
        <div className="space-y-4 animate-fade-up">
          <HistoryTable items={data.items} onDelete={remove} />
          <div className="flex items-center justify-between text-sm text-slate-500">
            <span className="font-mono text-xs">
              page {page} / {totalPages} &middot; {data.total} total
            </span>
            <div className="flex gap-2">
              <button disabled={page <= 1} onClick={() => setPage(page - 1)} className="btn-ghost py-1.5">
                Prev
              </button>
              <button disabled={page >= totalPages} onClick={() => setPage(page + 1)} className="btn-ghost py-1.5">
                Next
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
