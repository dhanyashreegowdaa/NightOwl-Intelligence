import { lazy, Suspense } from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MotionConfig } from "framer-motion";
import { AppProvider } from "./context/AppContext";
import { AppShell } from "./components/AppShell";
import { OverviewPage } from "./pages/OverviewPage";

const StrategicPrioritiesPage = lazy(() => import("./pages/StrategicPrioritiesPage").then((m) => ({ default: m.StrategicPrioritiesPage })));
const FinancialPerformancePage = lazy(() => import("./pages/FinancialPerformancePage").then((m) => ({ default: m.FinancialPerformancePage })));
const MarketIntelligencePage = lazy(() => import("./pages/MarketIntelligencePage").then((m) => ({ default: m.MarketIntelligencePage })));
const CustomerOperationsPage = lazy(() => import("./pages/CustomerOperationsPage").then((m) => ({ default: m.CustomerOperationsPage })));
const ExperimentLabPage = lazy(() => import("./pages/ExperimentLabPage").then((m) => ({ default: m.ExperimentLabPage })));
const ScenarioStudioPage = lazy(() => import("./pages/ScenarioStudioPage").then((m) => ({ default: m.ScenarioStudioPage })));
const ForecastingPage = lazy(() => import("./pages/ForecastingPage").then((m) => ({ default: m.ForecastingPage })));
const StrategyOptimizerPage = lazy(() => import("./pages/StrategyOptimizerPage").then((m) => ({ default: m.StrategyOptimizerPage })));
const DecisionIntelligencePage = lazy(() => import("./pages/DecisionIntelligencePage").then((m) => ({ default: m.DecisionIntelligencePage })));
const BusinessAnswersPage = lazy(() => import("./pages/BusinessAnswersPage").then((m) => ({ default: m.BusinessAnswersPage })));
const MetricEvidencePage = lazy(() => import("./pages/MetricEvidencePage").then((m) => ({ default: m.MetricEvidencePage })));
const CfoMemoPage = lazy(() => import("./pages/CfoMemoPage").then((m) => ({ default: m.CfoMemoPage })));
const DataMethodologyPage = lazy(() => import("./pages/DataMethodologyPage").then((m) => ({ default: m.DataMethodologyPage })));
const ResearchIntelligencePage = lazy(() => import("./pages/ResearchIntelligencePage").then((m) => ({ default: m.ResearchIntelligencePage })));

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 5 * 60 * 1000,
    },
  },
});

function RouteFallback() {
  return (
    <div className="space-y-3 py-6" aria-busy="true" aria-label="Loading workspace">
      <div className="h-24 w-full animate-pulse border border-[#DDD9CE] bg-white/70" />
      <div className="h-56 w-full animate-pulse border border-[#DDD9CE] bg-white/70" />
    </div>
  );
}

export function App() {
  return (
    <MotionConfig reducedMotion="user">
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <AppProvider>
            <AppShell>
              <Suspense fallback={<RouteFallback />}>
                <Routes>
                  <Route path="/" element={<OverviewPage />} />
                  <Route path="/priorities" element={<StrategicPrioritiesPage />} />
                  <Route path="/financials" element={<FinancialPerformancePage />} />
                  <Route path="/markets" element={<MarketIntelligencePage />} />
                  <Route path="/operations" element={<CustomerOperationsPage />} />
                  <Route path="/experiment" element={<ExperimentLabPage />} />
                  <Route path="/simulator" element={<ScenarioStudioPage />} />
                  <Route path="/forecasting" element={<ForecastingPage />} />
                  <Route path="/strategy" element={<StrategyOptimizerPage />} />
                  <Route path="/decision-intelligence" element={<DecisionIntelligencePage />} />
                  <Route path="/business-answers" element={<BusinessAnswersPage />} />
                  <Route path="/cfo-memo" element={<CfoMemoPage />} />
                  <Route path="/research" element={<ResearchIntelligencePage />} />
                  <Route path="/research/metrics" element={<MetricEvidencePage />} />
                  <Route path="/data-methodology" element={<DataMethodologyPage />} />
                  <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
              </Suspense>
            </AppShell>
          </AppProvider>
        </BrowserRouter>
      </QueryClientProvider>
    </MotionConfig>
  );
}
export default App;
