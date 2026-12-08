/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  darkMode: "class",
  theme: {
    extend: {
      fontFamily: {
        display: ["'Space Grotesk'", "system-ui", "sans-serif"],
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["'JetBrains Mono'", "ui-monospace", "monospace"],
      },
      colors: {
        bg: {
          DEFAULT: "#07080d",
          panel: "#0e1018",
          elevated: "#161927",
        },
        border: {
          DEFAULT: "#23263a",
          soft: "#1a1d2b",
        },
        accent: {
          DEFAULT: "#8b5cf6",
          hover: "#a78bfa",
          cyan: "#22d3ee",
        },
        ai: "#fb5b8f",
        human: "#2dd4bf",
        warn: "#fbbf24",
      },
      backgroundImage: {
        "mesh": "radial-gradient(60% 50% at 15% 0%, rgba(139,92,246,0.16) 0%, transparent 60%), radial-gradient(50% 45% at 100% 20%, rgba(34,211,238,0.12) 0%, transparent 60%), radial-gradient(40% 40% at 50% 100%, rgba(251,91,143,0.08) 0%, transparent 60%)",
        "brand-gradient": "linear-gradient(135deg, #8b5cf6 0%, #22d3ee 100%)",
      },
      boxShadow: {
        glow: "0 0 0 1px rgba(139,92,246,0.25), 0 0 24px -4px rgba(139,92,246,0.45)",
        "glow-cyan": "0 0 0 1px rgba(34,211,238,0.25), 0 0 24px -4px rgba(34,211,238,0.45)",
        panel: "0 1px 0 0 rgba(255,255,255,0.03) inset, 0 8px 24px -12px rgba(0,0,0,0.6)",
      },
      keyframes: {
        scan: {
          "0%": { transform: "translateY(-100%)" },
          "100%": { transform: "translateY(100%)" },
        },
        "pulse-glow": {
          "0%, 100%": { opacity: 0.5 },
          "50%": { opacity: 1 },
        },
        "fade-up": {
          "0%": { opacity: 0, transform: "translateY(8px)" },
          "100%": { opacity: 1, transform: "translateY(0)" },
        },
      },
      animation: {
        scan: "scan 2.2s ease-in-out infinite",
        "pulse-glow": "pulse-glow 2s ease-in-out infinite",
        "fade-up": "fade-up 0.35s ease-out",
      },
    },
  },
  plugins: [],
};
