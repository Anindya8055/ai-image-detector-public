import { Doughnut } from "react-chartjs-2";
import { ArcElement, Chart as ChartJS, Legend, Tooltip } from "chart.js";
import type { Verdict } from "../types";
import { VERDICT_HEX } from "../utils/verdict";

ChartJS.register(ArcElement, Tooltip, Legend);

interface ConfidenceGaugeProps {
  confidence: number; // 0..1
  verdict: Verdict;
}

export function ConfidenceGauge({ confidence, verdict }: ConfidenceGaugeProps) {
  const pct = Math.round(confidence * 100);
  const color = VERDICT_HEX[verdict];

  const data = {
    labels: ["Confidence", "Remainder"],
    datasets: [
      {
        data: [pct, 100 - pct],
        backgroundColor: [color, "#1a1d2b"],
        borderWidth: 0,
        cutout: "78%",
      },
    ],
  };

  return (
    <div className="panel p-4 relative">
      <h3 className="label-caps mb-4">Confidence Gauge</h3>
      <div className="relative w-40 h-40 mx-auto">
        <Doughnut data={data} options={{ plugins: { legend: { display: false }, tooltip: { enabled: false } } }} />
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="font-display text-3xl font-semibold text-white">{pct}%</span>
          <span className="text-[10px] uppercase tracking-widest text-slate-500 mt-0.5">certainty</span>
        </div>
      </div>
    </div>
  );
}
