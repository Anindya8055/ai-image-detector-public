import type { Verdict } from "../types";

// Single source of truth for verdict -> color across badges, meters, and gauges,
// so "who won" always renders in the same color everywhere on the page.
export const VERDICT_HEX: Record<Verdict, string> = {
  "AI Generated": "#fb5b8f",
  Human: "#2dd4bf",
  "AI Edited": "#fbbf24",
  Unknown: "#64748b",
};

export const VERDICT_BAR_CLASS: Record<Verdict, string> = {
  "AI Generated": "bg-ai",
  Human: "bg-human",
  "AI Edited": "bg-warn",
  Unknown: "bg-slate-500",
};

export const VERDICT_GLOW_SHADOW: Record<Verdict, string> = {
  "AI Generated": "shadow-[0_0_10px_1px_rgba(251,91,143,0.6)]",
  Human: "shadow-[0_0_10px_1px_rgba(45,212,191,0.6)]",
  "AI Edited": "shadow-[0_0_10px_1px_rgba(251,191,36,0.6)]",
  Unknown: "shadow-none",
};

export const VERDICT_BADGE_CLASS: Record<Verdict, string> = {
  "AI Generated": "badge-ai",
  Human: "badge-human",
  "AI Edited": "badge-warn",
  Unknown: "badge-unknown",
};

export const VERDICT_ICON: Record<Verdict, string> = {
  "AI Generated": "◈",
  Human: "◉",
  "AI Edited": "◐",
  Unknown: "◇",
};

export function verdictOf(v: string): Verdict {
  return (["AI Generated", "Human", "AI Edited", "Unknown"] as const).includes(v as Verdict)
    ? (v as Verdict)
    : "Unknown";
}
