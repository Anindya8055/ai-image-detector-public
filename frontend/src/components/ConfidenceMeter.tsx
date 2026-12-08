import type { Verdict } from "../types";
import { VERDICT_BAR_CLASS, VERDICT_GLOW_SHADOW } from "../utils/verdict";

interface ConfidenceMeterProps {
  confidence: number; // 0..1
  verdict: Verdict;
}

export function ConfidenceMeter({ confidence, verdict }: ConfidenceMeterProps) {
  const pct = Math.round(confidence * 100);

  return (
    <div>
      <div className="flex justify-between items-baseline mb-2">
        <span className="label-caps">Confidence</span>
        <span className="font-display font-semibold text-lg text-white">{pct}%</span>
      </div>
      <div className="h-1.5 w-full rounded-full bg-bg-elevated overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-500 ${VERDICT_BAR_CLASS[verdict]} ${VERDICT_GLOW_SHADOW[verdict]}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
}
