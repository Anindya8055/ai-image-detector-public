import { useCallback, useState } from "react";
import { detectImage } from "../services/api";
import type { DetectionResponse } from "../types";

interface UseDetectImageState {
  result: DetectionResponse | null;
  loading: boolean;
  error: string | null;
}

export function useDetectImage() {
  const [state, setState] = useState<UseDetectImageState>({ result: null, loading: false, error: null });

  const run = useCallback(async (file: File) => {
    setState({ result: null, loading: true, error: null });
    try {
      const result = await detectImage(file);
      setState({ result, loading: false, error: null });
      return result;
    } catch (err) {
      const message = err instanceof Error ? err.message : "Detection failed.";
      setState({ result: null, loading: false, error: message });
      return null;
    }
  }, []);

  const reset = useCallback(() => setState({ result: null, loading: false, error: null }), []);

  return { ...state, run, reset };
}
