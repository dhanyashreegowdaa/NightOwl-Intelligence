import type {
  BusinessAnswer,
  DataQualityResponse,
  DayNightBand,
  DecisionCapabilitiesResponse,
  DecisionResponse,
  ExperimentResponse,
  FilterOptionsResponse,
  FinancialsResponse,
  ForecastBacktestResponse,
  ForecastDemandResponse,
  ForecastFinancialOutlookResponse,
  ForecastModelsResponse,
  ForecastOverviewResponse,
  GlobalFilters,
  HealthResponse,
  MarketsResponse,
  MetricEvidence,
  OperationsResponse,
  OptimizerBaselineMode,
  OptimizerBaselineResponse,
  OptimizerPortfolioResponse,
  OptimizerScopeLevel,
  OptimizerSolveResponse,
  OptimizerStressSuite,
  OverviewResponse,
  RefundScenario,
  ResearchCapabilitiesResponse,
  ResearchResponse,
  SimulatorBaselineResponse,
  SimulatorInputsPayload,
  SimulatorRunResponse,
} from "../types/api";

const BASE = "/api/v1";

async function fetchJson<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    const text = await res.text();
    throw new Error(`API ${res.status}: ${text || res.statusText}`);
  }
  return res.json() as Promise<T>;
}

function qs(params: Record<string, string | undefined | null>): string {
  const sp = new URLSearchParams();
  Object.entries(params).forEach(([k, v]) => {
    if (v !== undefined && v !== null && v !== "") sp.set(k, v);
  });
  const s = sp.toString();
  return s ? `?${s}` : "";
}

export const api = {
  health: () => fetchJson<HealthResponse>(`${BASE}/health`),
  filters: () => fetchJson<FilterOptionsResponse>(`${BASE}/filters`),
  overview: (f: GlobalFilters) =>
    fetchJson<OverviewResponse>(
      `${BASE}/overview${qs({
        start_date: f.startDate,
        end_date: f.endDate,
        cities: f.cities.length ? f.cities.join(",") : undefined,
        scenario: f.scenario,
        experiment_group: f.experimentGroup !== "all" ? f.experimentGroup : undefined,
      })}`
    ),
  financials: (f: GlobalFilters, band: DayNightBand) =>
    fetchJson<FinancialsResponse>(
      `${BASE}/financials${qs({
        start_date: f.startDate,
        end_date: f.endDate,
        cities: f.cities.length ? f.cities.join(",") : undefined,
        stores: f.stores.length ? f.stores.join(",") : undefined,
        band,
        scenario: f.scenario,
        experiment_group: f.experimentGroup !== "all" ? f.experimentGroup : undefined,
      })}`
    ),
  markets: (f: GlobalFilters) =>
    fetchJson<MarketsResponse>(
      `${BASE}/markets${qs({
        start_date: f.startDate,
        end_date: f.endDate,
        cities: f.cities.length ? f.cities.join(",") : undefined,
        stores: f.stores.length ? f.stores.join(",") : undefined,
        scenario: f.scenario,
        experiment_group: f.experimentGroup !== "all" ? f.experimentGroup : undefined,
      })}`
    ),
  operations: (f: GlobalFilters) =>
    fetchJson<OperationsResponse>(
      `${BASE}/operations${qs({
        start_date: f.startDate,
        end_date: f.endDate,
        cities: f.cities.length ? f.cities.join(",") : undefined,
        stores: f.stores.length ? f.stores.join(",") : undefined,
        experiment_group: f.experimentGroup !== "all" ? f.experimentGroup : undefined,
      })}`
    ),
  experiment: () => fetchJson<ExperimentResponse>(`${BASE}/experiment`),
  simulatorBaseline: () => fetchJson<SimulatorBaselineResponse>(`${BASE}/simulator/baseline`),
  simulatorRun: (payload: SimulatorInputsPayload) =>
    fetchJson<SimulatorRunResponse>(`${BASE}/simulator/run`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  businessAnswers: () =>
    fetchJson<{ scope_fixed: boolean; count: number; answers: BusinessAnswer[] }>(`${BASE}/business-answers`),
  businessAnswersCsvUrl: `${BASE}/business-answers/export.csv`,
  dataQuality: () => fetchJson<DataQualityResponse>(`${BASE}/data-quality`),
  metrics: () => fetchJson<{ metrics: MetricEvidence[] }>(`${BASE}/metrics`),
  forecastOverview: () => fetchJson<ForecastOverviewResponse>(`${BASE}/forecast/overview`),
  forecastDemand: (horizon: 7 | 14, city?: string, storeId?: string) =>
    fetchJson<ForecastDemandResponse>(
      `${BASE}/forecast/demand${qs({ horizon: String(horizon), city, store_id: storeId })}`
    ),
  forecastModels: () => fetchJson<ForecastModelsResponse>(`${BASE}/forecast/models`),
  forecastBacktesting: (params: {
    model?: string;
    split: "validation" | "holdout";
    horizon: 1 | 7 | 14;
    city?: string;
  }) =>
    fetchJson<ForecastBacktestResponse>(
      `${BASE}/forecast/backtesting${qs({
        model: params.model,
        split: params.split,
        horizon: String(params.horizon),
        city: params.city,
      })}`
    ),
  forecastFinancialOutlook: (horizon: 7 | 14, scenario: RefundScenario, city?: string) =>
    fetchJson<ForecastFinancialOutlookResponse>(
      `${BASE}/forecast/financial-outlook${qs({ horizon: String(horizon), scenario, city })}`
    ),
  forecastExportCsvUrl: (horizon: 7 | 14) => `${BASE}/forecast/export.csv?horizon=${horizon}`,
  forecastBacktestingCsvUrl: `${BASE}/forecast/backtesting/export.csv`,
  optimizerBaseline: (params: {
    scope_level: OptimizerScopeLevel;
    entity_id?: string;
    baseline_mode: OptimizerBaselineMode;
    forecast_horizon: 7 | 14;
    refund_scenario: RefundScenario;
  }) =>
    fetchJson<OptimizerBaselineResponse>(
      `${BASE}/optimizer/baseline${qs({
        scope_level: params.scope_level,
        entity_id: params.entity_id,
        baseline_mode: params.baseline_mode,
        forecast_horizon: String(params.forecast_horizon),
        refund_scenario: params.refund_scenario,
      })}`
    ),
  optimizerSolve: (payload: Record<string, unknown>) =>
    fetchJson<OptimizerSolveResponse>(`${BASE}/optimizer/solve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  optimizerStressTest: (payload: Record<string, unknown>) =>
    fetchJson<OptimizerStressSuite>(`${BASE}/optimizer/stress-test`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  optimizerPortfolio: (payload: Record<string, unknown>) =>
    fetchJson<OptimizerPortfolioResponse>(`${BASE}/optimizer/portfolio`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  optimizerExportCsv: async (strategies: unknown[]) => {
    const res = await fetch(`${BASE}/optimizer/export`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ strategies }),
    });
    if (!res.ok) throw new Error(`Export failed (${res.status})`);
    return res.text();
  },
  researchCapabilities: () =>
    fetchJson<ResearchCapabilitiesResponse>(`${BASE}/research/capabilities`),
  researchStarterQuestions: () =>
    fetchJson<{ questions: { category: string; question: string }[] }>(`${BASE}/research/starter-questions`),
  researchQuery: (payload: Record<string, unknown>, signal?: AbortSignal) =>
    fetchJson<ResearchResponse>(`${BASE}/research/query`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal,
    }),
  researchExport: async (format: "markdown" | "csv" | "json", response: ResearchResponse) => {
    const res = await fetch(`${BASE}/research/export`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ format, response }),
    });
    if (!res.ok) throw new Error(`Research export failed (${res.status})`);
    return res.text();
  },
  decisionCapabilities: () =>
    fetchJson<DecisionCapabilitiesResponse>(`${BASE}/decisions/capabilities`),
  decisionAnalyze: (payload: Record<string, unknown>, signal?: AbortSignal) =>
    fetchJson<DecisionResponse>(`${BASE}/decisions/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
      signal,
    }),
  decisionExport: async (
    format: "markdown" | "html" | "json" | "strategy_csv" | "risk_csv" | "action_csv",
    response: DecisionResponse
  ) => {
    const res = await fetch(`${BASE}/decisions/export`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ format, response }),
    });
    if (!res.ok) throw new Error(`Decision export failed (${res.status})`);
    return res.text();
  },
};
