import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { MotionConfig } from "framer-motion";
import { AppProvider } from "./context/AppContext";
import { AppShell } from "./components/AppShell";
import { OverviewPage } from "./pages/OverviewPage";
import { StrategicPrioritiesPage } from "./pages/StrategicPrioritiesPage";
import { FinancialPerformancePage } from "./pages/FinancialPerformancePage";
import { MarketIntelligencePage } from "./pages/MarketIntelligencePage";
import { CustomerOperationsPage } from "./pages/CustomerOperationsPage";
import { ExperimentLabPage } from "./pages/ExperimentLabPage";
import { ScenarioStudioPage } from "./pages/ScenarioStudioPage";
import { ForecastingPage } from "./pages/ForecastingPage";
import { StrategyOptimizerPage } from "./pages/StrategyOptimizerPage";
import { DecisionIntelligencePage } from "./pages/DecisionIntelligencePage";
import { BusinessAnswersPage } from "./pages/BusinessAnswersPage";
import { MetricEvidencePage } from "./pages/MetricEvidencePage";
import { CfoMemoPage } from "./pages/CfoMemoPage";
import { DataMethodologyPage } from "./pages/DataMethodologyPage";
import { ResearchIntelligencePage } from "./pages/ResearchIntelligencePage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
      retry: 1,
      staleTime: 5 * 60 * 1000,
    },
  },
});

export function App() {
  return (
    <MotionConfig reducedMotion="user">
      <QueryClientProvider client={queryClient}>
        <BrowserRouter>
          <AppProvider>
            <AppShell>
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
            </AppShell>
          </AppProvider>
        </BrowserRouter>
      </QueryClientProvider>
    </MotionConfig>
  );
}
export default App;
