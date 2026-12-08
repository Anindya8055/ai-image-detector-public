import { Bar } from "react-chartjs-2";
import {
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  Tooltip,
} from "chart.js";

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend);

interface ProbabilityChartProps {
  aiProbability: number;
  humanProbability: number;
}

export function ProbabilityChart({ aiProbability, humanProbability }: ProbabilityChartProps) {
  const data = {
    labels: ["AI Generated", "Human"],
    datasets: [
      {
        label: "Probability (%)",
        data: [Math.round(aiProbability * 100), Math.round(humanProbability * 100)],
        backgroundColor: ["#fb5b8f", "#2dd4bf"],
        borderRadius: 8,
        maxBarThickness: 56,
      },
    ],
  };

  const options = {
    responsive: true,
    plugins: {
      legend: { display: false },
      tooltip: {
        backgroundColor: "#161927",
        borderColor: "#23263a",
        borderWidth: 1,
        titleFont: { family: "Inter" },
        bodyFont: { family: "'JetBrains Mono'" },
        padding: 10,
        cornerRadius: 8,
      },
    },
    scales: {
      y: {
        beginAtZero: true,
        max: 100,
        ticks: { color: "#64748b", font: { family: "'JetBrains Mono'", size: 11 } },
        grid: { color: "#1a1d2b" },
        border: { display: false },
      },
      x: {
        ticks: { color: "#cbd5e1", font: { family: "Inter", size: 12 } },
        grid: { display: false },
        border: { display: false },
      },
    },
  };

  return (
    <div className="panel p-4">
      <h3 className="label-caps mb-4">AI vs Human Probability</h3>
      <Bar data={data} options={options} />
    </div>
  );
}
