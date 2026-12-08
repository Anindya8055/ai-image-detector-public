import { useCallback, useEffect, useState } from "react";
import { deleteHistoryItem, fetchHistory } from "../services/api";
import type { HistoryPage } from "../types";

export function useHistory(pageSize = 20) {
  const [page, setPage] = useState(1);
  const [data, setData] = useState<HistoryPage | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (targetPage: number) => {
    setLoading(true);
    setError(null);
    try {
      const result = await fetchHistory(targetPage, pageSize);
      setData(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load history.");
    } finally {
      setLoading(false);
    }
  }, [pageSize]);

  useEffect(() => {
    void load(page);
  }, [page, load]);

  const remove = useCallback(async (id: string) => {
    await deleteHistoryItem(id);
    await load(page);
  }, [load, page]);

  return { data, loading, error, page, setPage, refresh: () => load(page), remove };
}
