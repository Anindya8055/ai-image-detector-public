// Fetch wrapper for the backend API. Calls go directly to the backend origin (not same-origin)
// because the API paths (/history, /detect, ...) intentionally match the frontend's own SPA
// routes, so a same-origin dev proxy would intercept direct browser navigation to those routes.
import type { BatchDetectionResponse, DetectionResponse, HealthResponse, HistoryPage } from "../types";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "http://127.0.0.1:8000";

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail ?? detail;
    } catch {
      // ignore JSON parse failure, keep statusText
    }
    throw new Error(detail);
  }
  return (await res.json()) as T;
}

export async function detectImage(file: File): Promise<DetectionResponse> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${API_BASE_URL}/detect`, { method: "POST", body: form });
  return handle<DetectionResponse>(res);
}

export async function batchDetectImages(files: File[]): Promise<BatchDetectionResponse> {
  const form = new FormData();
  files.forEach((f) => form.append("files", f));
  const res = await fetch(`${API_BASE_URL}/batch-detect`, { method: "POST", body: form });
  return handle<BatchDetectionResponse>(res);
}

export async function fetchHistory(page = 1, pageSize = 20): Promise<HistoryPage> {
  const res = await fetch(`${API_BASE_URL}/history?page=${page}&page_size=${pageSize}`);
  return handle<HistoryPage>(res);
}

export async function deleteHistoryItem(id: string): Promise<{ deleted: boolean; id: string }> {
  const res = await fetch(`${API_BASE_URL}/history/${id}`, { method: "DELETE" });
  return handle(res);
}

export async function fetchHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE_URL}/health`);
  return handle<HealthResponse>(res);
}

export function resolveMediaUrl(path: string): string {
  return path.startsWith("http") ? path : `${API_BASE_URL}${path}`;
}
