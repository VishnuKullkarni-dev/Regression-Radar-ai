// src/components/layout/Sidebar.tsx
import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  Clock,
  Zap,
  Activity,
} from "lucide-react";

const nav = [
  { to: "/", icon: LayoutDashboard, label: "Overview" },
  { to: "/analyze", icon: Zap, label: "Analyze PR" },
  { to: "/history", icon: Clock, label: "History" },
];

export function Sidebar() {
  return (
    <aside className="sticky top-0 z-20 flex w-full shrink-0 flex-col border-b border-[#1e1e28] bg-[#0d0d14] md:fixed md:left-0 md:top-0 md:h-screen md:w-56 md:border-b-0 md:border-r">
      {/* Logo */}
      <div className="px-5 py-5 border-b border-[#1e1e28]">
        <div className="flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-lg bg-blue-600 flex items-center justify-center flex-shrink-0">
            <Activity className="w-4 h-4 text-white" />
          </div>
          <div>
            <div className="text-sm font-semibold text-white leading-tight">Regression Radar</div>
            <div className="text-[10px] text-zinc-600 uppercase tracking-wider">PR Risk Analysis</div>
          </div>
        </div>
      </div>

      {/* Navigation */}
      <nav aria-label="Main navigation" className="flex flex-row gap-1 overflow-x-auto px-2 py-2 md:flex-1 md:flex-col md:space-y-0.5 md:overflow-visible md:px-3 md:py-4">
        {nav.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            className={({ isActive }: { isActive: boolean }) =>
              `flex shrink-0 items-center gap-2.5 rounded-lg px-3 py-2 text-sm transition-colors ${
                isActive
                  ? "bg-blue-600/15 text-blue-400 font-medium"
                  : "text-zinc-500 hover:text-zinc-200 hover:bg-white/5"
              }`
            }
          >
            <Icon className="w-4 h-4 flex-shrink-0" />
            {label}
          </NavLink>
        ))}
      </nav>

      {/* Backend status indicator */}
      <div className="hidden border-t border-[#1e1e28] px-4 py-3 md:block">
        <BackendPing />
      </div>
    </aside>
  );
}

function BackendPing() {
  const [ok, setOk] = React.useState<boolean | null>(null);

  React.useEffect(() => {
    fetch("/ready")
      .then((r) => r.ok && setOk(true))
      .catch(() => setOk(false));
    const id = setInterval(() => {
      fetch("/ready")
        .then((r) => r.ok && setOk(true))
        .catch(() => setOk(false));
    }, 15_000);
    return () => clearInterval(id);
  }, []);

  return (
    <div role="status" aria-live="polite" className="flex items-center gap-2 text-xs">
      <span
        className={`w-1.5 h-1.5 rounded-full ${
          ok === null ? "bg-zinc-600 animate-pulse" : ok ? "bg-emerald-500" : "bg-red-500"
        }`}
      />
      <span className={ok === null ? "text-zinc-600" : ok ? "text-zinc-500" : "text-red-500"}>
        {ok === null ? "Connecting…" : ok ? "API connected" : "API offline"}
      </span>
    </div>
  );
}

import React from "react";
