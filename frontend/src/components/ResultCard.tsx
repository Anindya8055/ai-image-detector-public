import type { DetectionResponse } from "../types";
import { VERDICT_BADGE_CLASS, VERDICT_ICON, verdictOf } from "../utils/verdict";
import { ConfidenceGauge } from "./ConfidenceGauge";
import { ConfidenceMeter } from "./ConfidenceMeter";
import { ExplanationList } from "./ExplanationList";
import { MetadataPanel } from "./MetadataPanel";
import { ProbabilityChart } from "./ProbabilityChart";

interface ResultCardProps {
  result: DetectionResponse;
  previewUrl: string | null;
}

export function ResultCard({ result, previewUrl }: ResultCardProps) {
  const verdict = verdictOf(result.verdict);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
      <div className="lg:col-span-1 space-y-5">
        {previewUrl && (
          <div className="panel p-2">
            <img src={previewUrl} alt="Uploaded preview" className="rounded-xl w-full object-cover max-h-96" />
          </div>
        )}
        <div className={`badge ${VERDICT_BADGE_CLASS[verdict]} w-full justify-center py-3 text-base`}>
          <span className="text-lg leading-none">{VERDICT_ICON[verdict]}</span>
          {result.verdict}
        </div>
        <div className="panel p-4">
          <ConfidenceMeter confidence={result.confidence} verdict={verdict} />
        </div>
        <div className="panel p-4 text-xs font-mono text-slate-400 space-y-1.5">
          <div className="flex justify-between gap-4">
            <span className="text-slate-500">model</span>
            <span className="text-slate-300 text-right break-all">{result.model_used}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-slate-500">latency</span>
            <span className="text-slate-300">{result.processing_time_ms.toFixed(1)} ms</span>
          </div>
        </div>
      </div>

      <div className="lg:col-span-2 grid grid-cols-1 md:grid-cols-2 gap-5">
        <ProbabilityChart aiProbability={result.ai_probability} humanProbability={result.human_probability} />
        <ConfidenceGauge confidence={result.confidence} verdict={verdict} />
        <div className="md:col-span-2">
          <ExplanationList reasons={result.explanation} />
        </div>
        <div className="md:col-span-2">
          <MetadataPanel metadata={result.metadata} processingTimeMs={result.processing_time_ms} />
        </div>
      </div>
    </div>
  );
}
