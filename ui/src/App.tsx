// src/App.tsx
import { lazy, Suspense } from "react";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { AppShell } from "./components/layout/AppShell";

const Overview = lazy(() => import("./pages/Overview").then((module) => ({ default: module.Overview })));
const AnalyzePR = lazy(() => import("./pages/AnalyzePR").then((module) => ({ default: module.AnalyzePR })));
const History = lazy(() => import("./pages/History").then((module) => ({ default: module.History })));

export default function App() {
  return (
    <BrowserRouter>
      <Suspense fallback={<div role="status" className="p-6">Loading…</div>}>
        <Routes>
          <Route element={<AppShell />}>
            <Route path="/" element={<Overview />} />
            <Route path="/analyze" element={<AnalyzePR />} />
            <Route path="/history" element={<History />} />
          </Route>
        </Routes>
      </Suspense>
    </BrowserRouter>
  );
}
