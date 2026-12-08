import { NavLink, Route, Routes } from "react-router-dom";
import { HistoryPage } from "./pages/HistoryPage";
import { HomePage } from "./pages/HomePage";

function Logo() {
  return (
    <div className="flex items-center gap-2.5">
      <div className="relative w-8 h-8 shrink-0">
        <svg viewBox="0 0 32 32" className="w-8 h-8">
          <defs>
            <linearGradient id="logo-grad" x1="0" y1="0" x2="1" y2="1">
              <stop offset="0%" stopColor="#8b5cf6" />
              <stop offset="100%" stopColor="#22d3ee" />
            </linearGradient>
          </defs>
          <rect x="1" y="1" width="30" height="30" rx="9" fill="url(#logo-grad)" opacity="0.15" />
          <rect x="1" y="1" width="30" height="30" rx="9" stroke="url(#logo-grad)" strokeWidth="1.5" />
          <circle cx="16" cy="16" r="6" stroke="url(#logo-grad)" strokeWidth="1.8" fill="none" />
          <circle cx="16" cy="16" r="1.6" fill="url(#logo-grad)" />
          <path d="M16 6.5V9.5M16 22.5V25.5M6.5 16H9.5M22.5 16H25.5" stroke="url(#logo-grad)" strokeWidth="1.5" strokeLinecap="round" />
        </svg>
      </div>
      <span className="font-display font-semibold text-lg tracking-tight text-white">
        Veritas
      </span>
    </div>
  );
}

function NavItem({ to, end, children }: { to: string; end?: boolean; children: React.ReactNode }) {
  return (
    <NavLink
      to={to}
      end={end}
      className={({ isActive }) =>
        `relative px-3 py-1.5 rounded-lg text-sm font-medium transition-colors ${
          isActive ? "text-white bg-white/[0.06]" : "text-slate-400 hover:text-slate-200"
        }`
      }
    >
      {({ isActive }) => (
        <>
          {children}
          {isActive && (
            <span className="absolute -bottom-[13px] left-1/2 -translate-x-1/2 h-[2px] w-6 rounded-full bg-brand-gradient" />
          )}
        </>
      )}
    </NavLink>
  );
}

export default function App() {
  return (
    <div className="min-h-screen bg-bg text-slate-100">
      <nav className="sticky top-0 z-20 border-b border-border/60 bg-bg/70 backdrop-blur-md">
        <div className="max-w-6xl mx-auto px-4 sm:px-6 py-3.5 flex items-center justify-between">
          <Logo />
          <div className="flex items-center gap-1">
            <NavItem to="/" end>
              Detect
            </NavItem>
            <NavItem to="/history">History</NavItem>
          </div>
        </div>
      </nav>
      <Routes>
        <Route path="/" element={<HomePage />} />
        <Route path="/history" element={<HistoryPage />} />
      </Routes>
    </div>
  );
}
