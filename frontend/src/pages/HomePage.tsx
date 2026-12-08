import { useState } from "react";
import { BatchUploadPanel } from "../components/BatchUploadPanel";
import { ResultCard } from "../components/ResultCard";
import { UploadZone } from "../components/UploadZone";
import { useDetectImage } from "../hooks/useDetectImage";

export function HomePage() {
  const { result, loading, error, run, reset } = useDetectImage();
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [mode, setMode] = useState<"single" | "batch">("single");

  const onFileSelected = async (file: File) => {
    reset();
    setPreviewUrl(URL.createObjectURL(file));
    await run(file);
  };

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-10 space-y-8">
      <header className="space-y-3 animate-fade-up">
        <div className="label-caps flex items-center gap-2">
          <span className="w-1.5 h-1.5 rounded-full bg-human animate-pulse-glow" />
          Runs fully local &mdash; no data leaves this machine
        </div>
        <h1 className="font-display text-4xl sm:text-5xl font-semibold tracking-tight text-white">
          Is it real, or{" "}
          <span className="bg-brand-gradient bg-clip-text text-transparent">generated?</span>
        </h1>
        <p className="text-slate-400 max-w-xl">
          Drop an image below and an ensemble of vision models and signal-processing detectors will
          tell you what they see &mdash; with the reasoning shown, not just a verdict.
        </p>
      </header>

      <div className="inline-flex p-1 rounded-xl bg-bg-elevated border border-border">
        {(["single", "batch"] as const).map((m) => (
          <button
            key={m}
            onClick={() => setMode(m)}
            className={`relative px-4 py-2 rounded-lg text-sm font-medium transition-colors ${
              mode === m ? "text-white" : "text-slate-400 hover:text-slate-200"
            }`}
          >
            {mode === m && <span className="absolute inset-0 rounded-lg bg-brand-gradient shadow-glow -z-10" />}
            {m === "single" ? "Single Image" : "Batch Upload"}
          </button>
        ))}
      </div>

      {mode === "single" ? (
        <div className="space-y-6">
          <UploadZone onFileSelected={onFileSelected} disabled={loading} />
          {loading && (
            <div className="flex items-center gap-3 text-accent font-medium animate-fade-up">
              <span className="w-4 h-4 rounded-full border-2 border-accent/30 border-t-accent animate-spin" />
              Analyzing image across all detectors&hellip;
            </div>
          )}
          {error && (
            <div className="panel border-ai/30 px-4 py-3 text-ai text-sm animate-fade-up">{error}</div>
          )}
          {result && (
            <div className="animate-fade-up">
              <ResultCard result={result} previewUrl={previewUrl} />
            </div>
          )}
        </div>
      ) : (
        <BatchUploadPanel />
      )}
    </div>
  );
}
