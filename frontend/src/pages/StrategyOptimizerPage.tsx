import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import type { EChartsCoreOption } from "echarts";
import {
  AlertTriangle,
  Bookmark,
  CheckCircle2,
  Compass,
  Download,
  FileJson,
  Layers,
  Lock,
  Play,
  RotateCcw,
  ShieldCheck,
  Sliders,
  Trash2,
  Unlock,
} from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import {
  cn,
  formatDecimal,
  formatInr,
  formatInrCompact,
  formatPct,
} from "../services/format";
import {
  Badge,
  EmptyState,
  ErrorState,
  MetricStripItem,
  PageLoading,
  SectionHeader,
  Sheet,
} from "../components/ui";
import { EChart } from "../components/EChart";
import type {
  OptimizerBaselineMode,
  OptimizerObjective,
  OptimizerParetoPoint,
  OptimizerScopeLevel,
  OptimizerSolveResponse,
  OptimizerStrategyRow,
  OptimizerVariableBound,
  RefundScenario,
} from "../types/api";

type TabId = "frontier" | "constraints" | "comparison" | "portfolio" | "evidence";

const TABS: { id: TabId; label: string; icon: typeof Compass }[] = [
  { id: "frontier", label: "Strategy Frontier", icon: Compass },
  { id: "constraints", label: "Constraint Builder", icon: Sliders },
  { id: "comparison", label: "Strategy Comparison", icon: Layers },
  { id: "portfolio", label: "Market Allocation", icon: CheckCircle2 },
  { id: "evidence", label: "Decision Evidence", icon: ShieldCheck },
];

const SAVED_KEY = "nightowl_saved_strategies_v1";

interface SavedScenario {
  id: string;
  label: string;
  savedAt: string;
  scope: string;
  objective: string;
  refundScenario: RefundScenario;
  cmAfter: number;
  interventionPct: number;
  values: Record<string, number>;
}

const BASELINE_MODE_LABEL: Record<OptimizerBaselineMode, string> = {
  historical: "Historical Baseline (56 nights)",
  forecast_central: "Forecast Central (Phase 8A)",
  forecast_downside: "Forecast Downside (80% Lo)",
  forecast_upside: "Forecast Upside (80% Hi)",
};

function StatusBadge({ status }: { status: string }) {
  if (status === "FEASIBLE_LOCAL" || status === "STRESS_TESTED_FEASIBLE") {
    return <Badge tone="positive">{status === "STRESS_TESTED_FEASIBLE" ? "Stress-Tested" : "Feasible (Local)"}</Badge>;
  }
  if (status === "BASE_CASE_FEASIBLE") {
    return <Badge tone="warning">Base-Case Only</Badge>;
  }
  if (status === "INFEASIBLE") {
    return <Badge tone="negative">Infeasible</Badge>;
  }
  return <Badge tone="neutral">{status}</Badge>;
}

function downloadBlob(content: string, filename: string, mime: string) {
  const blob = new Blob([content], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

export function StrategyOptimizerPage() {
  const { showToast } = useApp();

  // Strategic Mandate state
  const [tab, setTab] = useState<TabId>("frontier");
  const [scopeLevel, setScopeLevel] = useState<OptimizerScopeLevel>("overall");
  const [entityId, setEntityId] = useState<string>("");
  const [baselineMode, setBaselineMode] = useState<OptimizerBaselineMode>("historical");
  const [forecastHorizon, setForecastHorizon] = useState<7 | 14>(7);
  const [refundScenario, setRefundScenario] = useState<RefundScenario>("A");
  const [objective, setObjective] = useState<OptimizerObjective>("break_even");
  const [targetCm, setTargetCm] = useState<number>(0);

  // Editable bounds synced from backend baseline
  const [bounds, setBounds] = useState<OptimizerVariableBound[]>([]);
  const [solveResult, setSolveResult] = useState<OptimizerSolveResponse | null>(null);
  const [solving, setSolving] = useState(false);
  const [solveError, setSolveError] = useState<string | null>(null);
  const [selectedPareto, setSelectedPareto] = useState<OptimizerParetoPoint | null>(null);

  // Saved local scenarios
  const [saved, setSaved] = useState<SavedScenario[]>(() => {
    try {
      const raw = localStorage.getItem(SAVED_KEY);
      return raw ? (JSON.parse(raw) as SavedScenario[]) : [];
    } catch {
      return [];
    }
  });

  // Portfolio controls
  const [avoidablePct, setAvoidablePct] = useState<number>(70);
  const [transferPct, setTransferPct] = useState<number>(0);
  const [capacityCap, setCapacityCap] = useState<string>("");
  const [activeStores, setActiveStores] = useState<string[]>([]);

  const baselineQ = useQuery({
    queryKey: ["optimizer-baseline", scopeLevel, entityId, baselineMode, forecastHorizon, refundScenario],
    queryFn: () =>
      api.optimizerBaseline({
        scope_level: scopeLevel,
        entity_id: scopeLevel === "overall" ? undefined : entityId || undefined,
        baseline_mode: baselineMode,
        forecast_horizon: forecastHorizon,
        refund_scenario: refundScenario,
      }),
    enabled: scopeLevel === "overall" || Boolean(entityId),
  });

  // Sync default bounds & store list whenever baseline loads
  useEffect(() => {
    if (!baselineQ.data) return;
    setBounds(baselineQ.data.bounds.map((b) => ({ ...b })));
    if (activeStores.length === 0) {
      setActiveStores(baselineQ.data.scopes.stores.map((s) => s.store_id));
    }
  }, [baselineQ.data]);

  const executeSolve = async (overrideBounds?: OptimizerVariableBound[]) => {
    const activeBounds = overrideBounds ?? bounds;
    if (!activeBounds.length) return;
    setSolving(true);
    setSolveError(null);
    setSelectedPareto(null);
    try {
      const res = await api.optimizerSolve({
        scope_level: scopeLevel,
        entity_id: scopeLevel === "overall" ? null : entityId || null,
        baseline_mode: baselineMode,
        forecast_horizon: forecastHorizon,
        refund_scenario: refundScenario,
        objective,
        target_contribution_inr: objective === "target_contribution" ? targetCm : objective === "break_even" || objective === "min_intervention" ? 0 : null,
        bounds: activeBounds.map((b) => ({
          name: b.name,
          lower: b.lower,
          upper: b.upper,
          locked: b.locked,
          weight: b.weight,
        })),
        include_pareto: true,
        pareto_samples: 240,
      });
      setSolveResult(res);
    } catch (err) {
      setSolveError((err as Error).message);
    } finally {
      setSolving(false);
    }
  };

  // Auto-run once on initial baseline load
  useEffect(() => {
    if (baselineQ.data && bounds.length > 0 && !solveResult && !solving) {
      void executeSolve(bounds);
    }
  }, [baselineQ.data, bounds.length]);

  const portfolioQ = useQuery({
    queryKey: ["optimizer-portfolio", avoidablePct, transferPct, refundScenario, capacityCap, activeStores.join(",")],
    queryFn: () =>
      api.optimizerPortfolio({
        avoidable_fixed_cost_pct: avoidablePct,
        demand_transfer_pct: transferPct,
        refund_scenario: refundScenario,
        max_orders_per_store_night_capacity: capacityCap ? Number(capacityCap) : null,
        active_store_ids: activeStores.length > 0 ? activeStores : undefined,
        config_name: `Custom Selection (${activeStores.length} Active)`,
      }),
    enabled: tab === "portfolio" && activeStores.length > 0,
  });

  const handleResetBounds = () => {
    if (!baselineQ.data) return;
    const fresh = baselineQ.data.bounds.map((b) => ({ ...b }));
    setBounds(fresh);
    setSolveError(null);
    showToast("Constraints reset to illustrative defaults");
    void executeSolve(fresh);
  };

  const handleSaveCurrent = () => {
    const sol = solveResult?.solution.best_solution;
    if (!sol || !solveResult) return;
    const item: SavedScenario = {
      id: `saved_${Date.now()}`,
      label: `${solveResult.solution.objective_label} (${refundScenario})`,
      savedAt: new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" }),
      scope: solveResult.meta.label,
      objective: solveResult.solution.objective,
      refundScenario,
      cmAfter: sol.financials.cm_after_store,
      interventionPct: sol.intervention_pct_rms,
      values: { ...sol.values },
    };
    const next = [item, ...saved].slice(0, 8);
    setSaved(next);
    try {
      localStorage.setItem(SAVED_KEY, JSON.stringify(next));
    } catch {
      // ignore storage quota errors
    }
    showToast("Scenario saved locally");
  };

  const handleDeleteSaved = (id: string) => {
    const next = saved.filter((s) => s.id !== id);
    setSaved(next);
    try {
      localStorage.setItem(SAVED_KEY, JSON.stringify(next));
    } catch {
      // ignore
    }
  };

  const handleExportCsv = async () => {
    if (!solveResult) return;
    try {
      const csv = await api.optimizerExportCsv(solveResult.strategies);
      downloadBlob(csv, "nightowl_optimization_strategies.csv", "text/csv;charset=utf-8");
      showToast("Exported strategy comparison CSV");
    } catch (err) {
      showToast((err as Error).message, "warning");
    }
  };

  const handleExportSummary = () => {
    if (!solveResult) return;
    downloadBlob(
      JSON.stringify(
        {
          exported_at: new Date().toISOString(),
          scope: solveResult.meta,
          solution: solveResult.solution,
          stress_test: solveResult.stress_test,
          strategies: solveResult.strategies,
        },
        null,
        2
      ),
      "nightowl_decision_summary.json",
      "application/json"
    );
    showToast("Exported decision summary JSON");
  };

  const updateBound = (name: string, patch: Partial<OptimizerVariableBound>) => {
    setBounds((cur) => cur.map((b) => (b.name === name ? { ...b, ...patch } : b)));
  };

  const toggleStore = (sid: string) => {
    setActiveStores((cur) => (cur.includes(sid) ? cur.filter((x) => x !== sid) : [...cur, sid]));
  };

  // Pareto ECharts scatter option (click any frontier point to inspect!)
  const paretoOption = useMemo<EChartsCoreOption>(() => {
    const p = solveResult?.pareto;
    if (!p) return {};
    const domData = p.dominated_sample.map((pt) => [pt.intervention_pct_rms, pt.cm_after_store, pt.downside_refund_exposure_inr, pt]);
    const frontData = p.frontier.map((pt) => [pt.intervention_pct_rms, pt.cm_after_store, pt.downside_refund_exposure_inr, pt]);
    const basePt = solveResult?.solution.baseline;

    return {
      animation: false,
      grid: { left: 72, right: 28, top: 64, bottom: 48 },
      legend: {
        top: 4,
        left: 0,
        textStyle: { color: "#26384A", fontSize: 11 },
      },
      tooltip: {
        trigger: "item",
        backgroundColor: "#101C2B",
        borderColor: "#C7AD80",
        borderWidth: 1,
        textStyle: { color: "#F4F3EF", fontSize: 11.5 },
        formatter: (params: unknown) => {
          const item = params as { data?: [number, number, number, OptimizerParetoPoint]; seriesName?: string };
          const pt = item.data?.[3];
          if (!pt) return "";
          return [
            `<div style="font-weight:600;color:#DFD0B4;margin-bottom:4px">${pt.label}${pt.is_pareto ? " · PARETO" : ""}</div>`,
            `Post-Fixed CM: <b>${formatInr(pt.cm_after_store, 0)}</b>`,
            `Intervention RMS: <b>${formatPct(pt.intervention_pct_rms, 2)}</b>`,
            `Refund Exposure (A−C): <b>${formatInr(pt.downside_refund_exposure_inr, 0)}</b>`,
            `Orders/sn: ${formatDecimal(pt.values.orders_per_store_night, 2)} · Basket: ₹${formatDecimal(pt.values.avg_basket_gmv, 0)}`,
          ].join("<br/>");
        },
      },
      xAxis: {
        type: "value",
        name: "Operational Intervention (Weighted RMS %)",
        nameLocation: "middle",
        nameGap: 28,
        nameTextStyle: { color: "#5C6B7C", fontSize: 10.5 },
        axisLabel: { color: "#5C6B7C", fontSize: 10.5, formatter: "{value}%" },
        splitLine: { lineStyle: { color: "#ECE9E1" } },
      },
      yAxis: {
        type: "value",
        name: "Conditional CM (INR)",
        nameGap: 14,
        nameTextStyle: { color: "#5C6B7C", fontSize: 10.5, align: "left", padding: [0, 0, 0, -28] },
        axisLabel: { color: "#5C6B7C", fontSize: 10.5, formatter: (v: number) => formatInrCompact(v) },
        splitLine: { lineStyle: { color: "#ECE9E1" } },
      },
      series: [
        {
          name: "Evaluated Candidates (Dominated)",
          type: "scatter",
          symbolSize: 6,
          itemStyle: { color: "rgba(92,107,124,0.30)" },
          data: domData,
        },
        {
          name: "Pareto Non-Dominated Frontier (Click)",
          type: "scatter",
          symbolSize: (val: number[]) => Math.max(9, Math.min(18, 10 + (val[2] || 0) / 150000)),
          itemStyle: { color: "#101C2B", borderColor: "#C7AD80", borderWidth: 1.5 },
          data: frontData,
          markLine: {
            silent: true,
            symbol: "none",
            data: [
              {
                yAxis: 0,
                lineStyle: { color: "#B34040", type: "dashed", width: 1.2 },
                label: { formatter: "Break-Even (₹0)", color: "#8F2E2E", fontSize: 10, position: "insideEndTop" },
              },
            ],
          },
        },
        ...(basePt
          ? [
              {
                name: "Current Baseline",
                type: "scatter",
                symbol: "diamond",
                symbolSize: 14,
                itemStyle: { color: "#B34040", borderColor: "#FFFFFF", borderWidth: 1.5 },
                data: [[0, basePt.financials.cm_after_store, basePt.downside_refund_exposure_inr]],
                tooltip: {
                  formatter: () =>
                    `<b style="color:#DFD0B4">Current Baseline</b><br/>Post-Fixed CM: ${formatInr(basePt.financials.cm_after_store, 0)}<br/>Intervention: 0.00%`,
                },
              },
            ]
          : []),
      ],
    };
  }, [solveResult]);

  const handleParetoClick = (params: unknown) => {
    const p = params as { data?: [number, number, number, OptimizerParetoPoint] };
    if (p.data && p.data[3]) {
      setSelectedPareto(p.data[3]);
    }
  };

  if (baselineQ.isLoading) return <PageLoading rows={3} />;
  if (baselineQ.isError) return <ErrorState message={(baselineQ.error as Error).message} />;
  const baseData = baselineQ.data!;
  const sol = solveResult?.solution;
  const bestFin = sol?.best_solution?.financials;
  const baseFin = sol?.baseline.financials;

  const inspectTarget = selectedPareto
    ? {
        label: `${selectedPareto.label} (Pareto Point)`,
        cmAfter: selectedPareto.cm_after_store,
        interventionPct: selectedPareto.intervention_pct_rms,
        exposure: selectedPareto.downside_refund_exposure_inr,
        changes: selectedPareto.changes,
      }
    : sol?.best_solution
    ? {
        label: `${sol.objective_label} (Solver Output)`,
        cmAfter: sol.best_solution.financials.cm_after_store,
        interventionPct: sol.best_solution.intervention_pct_rms,
        exposure: sol.best_solution.downside_refund_exposure_inr,
        changes: sol.best_solution.changes,
      }
    : null;

  return (
    <div className="space-y-5">
      {/* ── A. STRATEGIC MANDATE MASTHEAD ──────────────────────────────────── */}
      <section className="bg-[#101C2B] text-white border border-[#101C2B] border-t-2 border-t-[#C7AD80] p-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-white/10 pb-4">
          <div className="max-w-3xl">
            <div className="flex flex-wrap items-center gap-2 mb-2">
              <span className="eyebrow text-[#C7AD80]">Phase 8B · Strategic Profitability Optimizer</span>
              {sol && <StatusBadge status={sol.status} />}
            </div>
            <h2 className="text-[20px] sm:text-[23px] font-semibold tracking-tight leading-snug text-white">
              Strategy &amp; Capital Allocation — Constrained Optimization Desk
            </h2>
            <p className="mt-1.5 text-[12.5px] text-[#B6C4D4] leading-relaxed">
              Multi-start nonlinear solver (<code className="text-[#DFD0B4] text-[11.5px]">SLSQP</code>) with discrete
              integer store-night handling, powered directly by <code className="text-[#DFD0B4] text-[11.5px]">simulator.compute_scenario</code>.
              Default bounds are illustrative assumptions, not verified operational limits.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 shrink-0">
            <button
              type="button"
              onClick={() => void executeSolve()}
              disabled={solving}
              className="inline-flex items-center gap-1.5 border border-[#C7AD80] bg-[#C7AD80] px-3.5 py-1.5 text-[12px] font-semibold text-[#101C2B] hover:bg-[#DFD0B4] transition-colors disabled:opacity-60"
            >
              <Play className="h-3.5 w-3.5" /> {solving ? "Solving…" : "Run Optimization"}
            </button>
            <button
              type="button"
              onClick={handleResetBounds}
              className="inline-flex items-center gap-1.5 border border-white/25 bg-white/[0.06] px-2.5 py-1.5 text-[11.5px] font-medium text-[#CBD5E1] hover:text-white transition-colors"
            >
              <RotateCcw className="h-3.5 w-3.5" /> Reset
            </button>
            <button
              type="button"
              onClick={handleSaveCurrent}
              disabled={!sol?.best_solution}
              className="inline-flex items-center gap-1.5 border border-white/25 bg-white/[0.06] px-2.5 py-1.5 text-[11.5px] font-medium text-[#CBD5E1] hover:text-white transition-colors disabled:opacity-40"
            >
              <Bookmark className="h-3.5 w-3.5" /> Save
            </button>
          </div>
        </div>

        {/* Mandate Controls Strip */}
        <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3 text-[11.5px]">
          <label className="block lg:col-span-2">
            <span className="eyebrow text-[#9EB0C4] text-[9.5px] block mb-1">Objective</span>
            <select
              aria-label="Optimization objective"
              value={objective}
              onChange={(e) => setObjective(e.target.value as OptimizerObjective)}
              className="w-full border border-white/20 bg-[#17273B] px-2 py-1.5 text-white text-[11.5px]"
            >
              {baseData.objectives.map((o) => (
                <option key={o.id} value={o.id}>{o.label}</option>
              ))}
            </select>
          </label>

          {objective === "target_contribution" && (
            <label className="block">
              <span className="eyebrow text-[#9EB0C4] text-[9.5px] block mb-1">Target CM (INR)</span>
              <input
                type="number"
                value={targetCm}
                onChange={(e) => setTargetCm(Number(e.target.value))}
                className="w-full border border-white/20 bg-[#17273B] px-2 py-1.5 text-white text-[11.5px] tabular-nums"
              />
            </label>
          )}

          <label className="block">
            <span className="eyebrow text-[#9EB0C4] text-[9.5px] block mb-1">Scope Level</span>
            <select
              aria-label="Scope level"
              value={scopeLevel}
              onChange={(e) => {
                const lv = e.target.value as OptimizerScopeLevel;
                setScopeLevel(lv);
                if (lv === "city") setEntityId(baseData.scopes.cities[0] ?? "Bengaluru");
                else if (lv === "store") setEntityId(baseData.scopes.stores[0]?.store_id ?? "SBEN00");
                else setEntityId("");
              }}
              className="w-full border border-white/20 bg-[#17273B] px-2 py-1.5 text-white text-[11.5px]"
            >
              <option value="overall">Overall Network (16)</option>
              <option value="city">City Level</option>
              <option value="store">Individual Store</option>
            </select>
          </label>

          {scopeLevel !== "overall" && (
            <label className="block">
              <span className="eyebrow text-[#9EB0C4] text-[9.5px] block mb-1">Market / Store</span>
              <select
                aria-label="Select entity"
                value={entityId}
                onChange={(e) => setEntityId(e.target.value)}
                className="w-full border border-white/20 bg-[#17273B] px-2 py-1.5 text-white text-[11.5px]"
              >
                {scopeLevel === "city"
                  ? baseData.scopes.cities.map((c) => <option key={c} value={c}>{c}</option>)
                  : baseData.scopes.stores.map((s) => (
                      <option key={s.store_id} value={s.store_id}>{s.store_id} ({s.city})</option>
                    ))}
              </select>
            </label>
          )}

          <label className="block">
            <span className="eyebrow text-[#9EB0C4] text-[9.5px] block mb-1">Baseline Mode</span>
            <select
              aria-label="Baseline mode"
              value={baselineMode}
              onChange={(e) => setBaselineMode(e.target.value as OptimizerBaselineMode)}
              className="w-full border border-white/20 bg-[#17273B] px-2 py-1.5 text-white text-[11.5px]"
            >
              {Object.entries(BASELINE_MODE_LABEL).map(([k, v]) => (
                <option key={k} value={k}>{v}</option>
              ))}
            </select>
          </label>

          {baselineMode !== "historical" && (
            <label className="block">
              <span className="eyebrow text-[#9EB0C4] text-[9.5px] block mb-1">Forecast Horizon</span>
              <select
                aria-label="Forecast horizon"
                value={forecastHorizon}
                onChange={(e) => setForecastHorizon(Number(e.target.value) as 7 | 14)}
                className="w-full border border-white/20 bg-[#17273B] px-2 py-1.5 text-white text-[11.5px]"
              >
                <option value={7}>7 Nights (23–29 Nov)</option>
                <option value={14}>14 Nights (23 Nov–06 Dec)</option>
              </select>
            </label>
          )}

          <label className="block">
            <span className="eyebrow text-[#9EB0C4] text-[9.5px] block mb-1">Refund Scenario</span>
            <select
              aria-label="Refund scenario"
              value={refundScenario}
              onChange={(e) => setRefundScenario(e.target.value as RefundScenario)}
              className="w-full border border-white/20 bg-[#17273B] px-2 py-1.5 text-white text-[11.5px]"
            >
              <option value="A">Scenario A · Official (0%)</option>
              <option value="B">Scenario B · Sensitivity (22%)</option>
              <option value="C">Scenario C · Stress (100%)</option>
            </select>
          </label>
        </div>

        {/* Result Strip */}
        <div className="mt-5 pt-4 border-t border-white/10 grid grid-cols-2 lg:grid-cols-4 gap-6">
          <MetricStripItem
            dark
            label="Baseline Post-Fixed CM"
            value={baseFin ? formatInrCompact(baseFin.cm_after_store) : "—"}
            subtext={baseFin ? `${formatInr(baseFin.cm_after_per_order, 2)} / order · Not net profit` : "Run solver"}
            tone={(baseFin?.cm_after_store ?? 0) < 0 ? "negative" : "positive"}
          />
          <MetricStripItem
            dark
            label="Optimized Post-Fixed CM"
            value={bestFin ? formatInrCompact(Math.abs(bestFin.cm_after_store) < 0.05 ? 0 : bestFin.cm_after_store) : "—"}
            subtext={sol ? `Δ ${formatInrCompact(sol.delta_cm_after_inr, true)} vs baseline` : ""}
            tone={(bestFin?.cm_after_store ?? -1) < -0.05 ? "negative" : "positive"}
          />
          <MetricStripItem
            dark
            label="Weighted Intervention (RMS)"
            value={sol?.best_solution ? formatPct(sol.best_solution.intervention_pct_rms, 2) : "—"}
            subtext="Preferences, not implementation cost"
            tone="warning"
          />
          <MetricStripItem
            dark
            label="Stress Survival (Descriptive)"
            value={
              solveResult?.stress_test
                ? `${solveResult.stress_test.scenarios_viable_count}/${solveResult.stress_test.scenarios_total}`
                : "—"
            }
            subtext="Not a statistical probability"
          />
        </div>
      </section>

      {solveError && <ErrorState message={solveError} />}

      {sol?.status === "INFEASIBLE" && sol.infeasibility_reason && (
        <div className="flex items-start gap-2.5 border border-[#E7C6C6] bg-[#F9EDED] px-4 py-3 text-[12.5px] text-[#8F2E2E]">
          <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
          <div>
            <strong>Infeasible Under Active Bounds:</strong> {sol.infeasibility_reason}
          </div>
        </div>
      )}

      {/* ── WORKSPACE TABS ─────────────────────────────────────────────────── */}
      <Sheet className="p-0 overflow-hidden">
        <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#DDD9CE] bg-[#F4F3EF]/60 px-4 py-2.5">
          <div className="flex flex-wrap items-center gap-1">
            {TABS.map((t) => {
              const Icon = t.icon;
              const active = tab === t.id;
              return (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => setTab(t.id)}
                  className={cn(
                    "inline-flex items-center gap-1.5 px-3 py-1.5 text-[12px] font-medium border transition-colors",
                    active
                      ? "bg-[#101C2B] text-white border-[#101C2B]"
                      : "bg-white text-[#26384A] border-[#DDD9CE] hover:border-[#101C2B]/40"
                  )}
                >
                  <Icon className="h-3.5 w-3.5" />
                  {t.label}
                </button>
              );
            })}
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => void handleExportCsv()}
              disabled={!solveResult}
              className="inline-flex items-center gap-1 border border-[#DDD9CE] bg-white px-2.5 py-1 text-[11.5px] font-medium text-[#101C2B] hover:bg-[#F4F3EF] disabled:opacity-40"
            >
              <Download className="h-3.5 w-3.5" /> Strategy CSV
            </button>
            <button
              type="button"
              onClick={handleExportSummary}
              disabled={!solveResult}
              className="inline-flex items-center gap-1 border border-[#DDD9CE] bg-white px-2.5 py-1 text-[11.5px] font-medium text-[#101C2B] hover:bg-[#F4F3EF] disabled:opacity-40"
            >
              <FileJson className="h-3.5 w-3.5" /> Decision JSON
            </button>
          </div>
        </div>

        {/* ── TAB C: STRATEGY FRONTIER ─────────────────────────────────────── */}
        {tab === "frontier" && (
          <div className="p-5 space-y-5">
            {!solveResult?.pareto ? (
              <EmptyState title="No frontier computed yet" description="Click Run Optimization in the masthead to generate the Pareto frontier." />
            ) : (
              <div className="grid grid-cols-1 xl:grid-cols-3 gap-6">
                <div className="xl:col-span-2">
                  <SectionHeader
                    eyebrow="Multi-Objective Non-Dominated Trade-Off"
                    title={`Pareto Frontier (${solveResult.pareto.frontier_count} / ${solveResult.pareto.total_evaluated} evaluated)`}
                    subtitle="Click any Navy/Champagne frontier point to inspect its exact decision-variable vector and deltas. Bubble size reflects Scenario A−C refund exposure."
                  />
                  <EChart option={paretoOption} height={360} onClick={handleParetoClick} />
                </div>

                <div className="border border-[#DDD9CE] bg-[#F4F3EF]/35 p-4 space-y-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="eyebrow text-[#825D1F]">Inspected Strategy</div>
                      <h3 className="text-[13.5px] font-semibold text-[#101C2B] mt-0.5">
                        {inspectTarget?.label ?? "—"}
                      </h3>
                    </div>
                    {selectedPareto && (
                      <button
                        type="button"
                        onClick={() => setSelectedPareto(null)}
                        className="text-[11px] text-[#5C6B7C] underline hover:text-[#101C2B]"
                      >
                        Reset
                      </button>
                    )}
                  </div>

                  {inspectTarget && (
                    <>
                      <div className="grid grid-cols-2 gap-2 text-[11.5px] border-y border-[#DDD9CE] py-2.5 tabular-nums">
                        <div>
                          <div className="text-[#5C6B7C]">Post-Fixed CM</div>
                          <div className={cn("font-semibold text-[13.5px]", inspectTarget.cmAfter < -0.05 ? "text-[#B34040]" : "text-[#216B53]")}>
                            {formatInr(Math.abs(inspectTarget.cmAfter) < 0.05 ? 0 : inspectTarget.cmAfter, 0)}
                          </div>
                        </div>
                        <div>
                          <div className="text-[#5C6B7C]">Intervention RMS</div>
                          <div className="font-semibold text-[13.5px] text-[#101C2B]">
                            {formatPct(inspectTarget.interventionPct, 2)}
                          </div>
                        </div>
                        <div>
                          <div className="text-[#5C6B7C]">Refund Exposure A−C</div>
                          <div className="font-medium text-[#26384A]">
                            {formatInr(inspectTarget.exposure, 0)}
                          </div>
                        </div>
                      </div>

                      <div className="space-y-1.5 text-[11.5px] max-h-[280px] overflow-y-auto pr-1 tabular-nums">
                        {Object.entries(inspectTarget.changes).map(([k, ch]) => (
                          <div key={k} className="flex items-center justify-between gap-2 border-b border-[#ECE9E1] pb-1">
                            <span className="text-[#26384A] truncate">
                              {ch.locked ? "🔒 " : ""}
                              {ch.label}
                            </span>
                            <span className="font-medium text-[#101C2B] shrink-0">
                              {formatDecimal(ch.value, k === "operating_store_nights" ? 0 : 2)}
                              {ch.pct_change !== null && Math.abs(ch.pct_change) >= 0.05 && (
                                <span className={cn("ml-1 text-[10.5px]", ch.pct_change > 0 ? "text-[#825D1F]" : "text-[#216B53]")}>
                                  ({formatPct(ch.pct_change, 1, true)})
                                </span>
                              )}
                            </span>
                          </div>
                        ))}
                      </div>
                    </>
                  )}

                  {sol && sol.binding_constraints.length > 0 && (
                    <div className="pt-2 border-t border-[#DDD9CE]">
                      <div className="eyebrow text-[#5C6B7C] mb-1.5">Binding Constraints</div>
                      <div className="flex flex-wrap gap-1">
                        {sol.binding_constraints.map((bc, idx) => (
                          <Badge key={idx} tone={bc.type === "TARGET_FLOOR" ? "brand" : "warning"}>
                            {bc.label}: {bc.type === "TARGET_FLOOR" ? "Floor" : bc.type === "UPPER_BOUND" ? "Upper" : "Lower"}
                          </Badge>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ── TAB B: CONSTRAINT BUILDER ────────────────────────────────────── */}
        {tab === "constraints" && (
          <div className="p-5 space-y-4">
            <SectionHeader
              eyebrow="Editable Scenario Bounds & Preference Weights"
              title="Decision Variables"
              subtitle="Adjust bounds, lock/unlock individual levers, and assign intervention weights (management preferences, not observed implementation costs). Click Run Optimization to re-solve."
              action={
                <button
                  type="button"
                  onClick={() => void executeSolve()}
                  disabled={solving}
                  className="inline-flex items-center gap-1.5 bg-[#101C2B] px-3 py-1.5 text-[11.5px] font-semibold text-white hover:bg-[#17273B]"
                >
                  <Play className="h-3.5 w-3.5" /> {solving ? "Solving…" : "Re-Solve"}
                </button>
              }
            />
            <div className="overflow-x-auto border border-[#DDD9CE]">
              <table className="w-full text-[12px]">
                <thead className="bg-[#F4F3EF] text-[#5C6B7C] uppercase text-[10.5px] tracking-[0.05em]">
                  <tr>
                    <th className="px-3 py-2 text-left font-semibold">Variable</th>
                    <th className="px-3 py-2 text-right font-semibold">Baseline</th>
                    <th className="px-3 py-2 text-right font-semibold">Lower Bound</th>
                    <th className="px-3 py-2 text-right font-semibold">Upper Bound</th>
                    <th className="px-3 py-2 text-right font-semibold">Weight</th>
                    <th className="px-3 py-2 text-center font-semibold">State</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#ECE9E1] tabular-nums">
                  {bounds.map((b) => (
                    <tr key={b.name} className={cn("hover:bg-[#F4F3EF]/40", b.locked && "bg-[#F4F3EF]/45 opacity-85")}>
                      <td className="px-3 py-2">
                        <div className="font-semibold text-[#101C2B]">{b.label}</div>
                        <div className="text-[10.5px] text-[#5C6B7C]">{b.unit} · {b.interpretation}</div>
                      </td>
                      <td className="px-3 py-2 text-right font-medium text-[#26384A]">
                        {formatDecimal(b.baseline, b.is_integer ? 0 : 2)}
                      </td>
                      <td className="px-3 py-2 text-right">
                        <input
                          type="number"
                          step={b.is_integer ? 1 : 0.5}
                          disabled={b.locked}
                          value={b.lower}
                          onChange={(e) => updateBound(b.name, { lower: Number(e.target.value) })}
                          className="w-24 border border-[#DDD9CE] bg-white px-2 py-1 text-right text-[11.5px] disabled:bg-[#F4F3EF]"
                        />
                      </td>
                      <td className="px-3 py-2 text-right">
                        <input
                          type="number"
                          step={b.is_integer ? 1 : 0.5}
                          disabled={b.locked}
                          value={b.upper}
                          onChange={(e) => updateBound(b.name, { upper: Number(e.target.value) })}
                          className="w-24 border border-[#DDD9CE] bg-white px-2 py-1 text-right text-[11.5px] disabled:bg-[#F4F3EF]"
                        />
                      </td>
                      <td className="px-3 py-2 text-right">
                        <input
                          type="number"
                          min={0}
                          step={0.1}
                          disabled={b.locked}
                          value={b.weight}
                          onChange={(e) => updateBound(b.name, { weight: Math.max(0, Number(e.target.value)) })}
                          className="w-16 border border-[#DDD9CE] bg-white px-2 py-1 text-right text-[11.5px] disabled:bg-[#F4F3EF]"
                        />
                      </td>
                      <td className="px-3 py-2 text-center">
                        <button
                          type="button"
                          onClick={() => updateBound(b.name, { locked: !b.locked })}
                          aria-label={b.locked ? `Unlock ${b.label}` : `Lock ${b.label}`}
                          className={cn(
                            "inline-flex items-center gap-1 border px-2 py-1 text-[10.5px] font-semibold",
                            b.locked
                              ? "border-[#DDD9CE] bg-white text-[#5C6B7C]"
                              : "border-[#101C2B] bg-[#101C2B] text-white"
                          )}
                        >
                          {b.locked ? <><Lock className="h-3 w-3" /> Locked</> : <><Unlock className="h-3 w-3" /> Free</>}
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* ── TAB D: STRATEGY COMPARISON ───────────────────────────────────── */}
        {tab === "comparison" && (
          <div className="p-5 space-y-6">
            <SectionHeader
              eyebrow="Single-Lever vs. Balanced Multi-Lever"
              title="Strategy Archetype Comparison"
              subtitle="Every archetype respects your active bounds and scope. Single-lever fee restoration assumes NO unverified demand elasticity."
            />
            {!solveResult ? (
              <EmptyState title="No comparison available" description="Run optimization first to compare strategies." />
            ) : (
              <div className="overflow-x-auto border border-[#DDD9CE]">
                <table className="w-full text-[12px]">
                  <thead className="bg-[#F4F3EF] text-[#5C6B7C] uppercase text-[10.5px] tracking-[0.05em]">
                    <tr>
                      <th className="px-3 py-2 text-left font-semibold">Strategy</th>
                      <th className="px-3 py-2 text-left font-semibold">Status</th>
                      <th className="px-3 py-2 text-right font-semibold">Post-Fixed CM</th>
                      <th className="px-3 py-2 text-right font-semibold">CM / Order</th>
                      <th className="px-3 py-2 text-right font-semibold">Intervention RMS</th>
                      <th className="px-3 py-2 text-right font-semibold">Scen A / B / C</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#ECE9E1] tabular-nums">
                    {solveResult.strategies.map((s: OptimizerStrategyRow) => (
                      <tr key={s.strategy_id} className="hover:bg-[#F4F3EF]/40 align-top">
                        <td className="px-3 py-2.5">
                          <div className="font-semibold text-[#101C2B]">{s.label}</div>
                          <div className="text-[11px] text-[#5C6B7C] mt-0.5 max-w-xs">{s.description}</div>
                          {s.infeasibility_reason && (
                            <div className="text-[10.5px] text-[#8F2E2E] mt-1">{s.infeasibility_reason}</div>
                          )}
                        </td>
                        <td className="px-3 py-2.5"><StatusBadge status={s.status} /></td>
                        <td className={cn("px-3 py-2.5 text-right font-semibold", (s.cm_after_store ?? -1) < -0.05 ? "text-[#B34040]" : "text-[#216B53]")}>
                          {formatInr(s.cm_after_store, 0)}
                        </td>
                        <td className="px-3 py-2.5 text-right">{formatInr(s.cm_per_order, 2)}</td>
                        <td className="px-3 py-2.5 text-right font-medium">{formatPct(s.intervention_pct_rms, 2)}</td>
                        <td className="px-3 py-2.5 text-right text-[11px] text-[#5C6B7C]">
                          {s.scenarios
                            ? `${formatInrCompact(s.scenarios.A)} / ${formatInrCompact(s.scenarios.B)} / ${formatInrCompact(s.scenarios.C)}`
                            : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}

            {saved.length > 0 && (
              <div>
                <SectionHeader eyebrow="Browser Storage" title={`Saved Scenarios (${saved.length})`} />
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                  {saved.map((sc) => (
                    <div key={sc.id} className="border border-[#DDD9CE] bg-white p-3.5 text-[12px]">
                      <div className="flex items-start justify-between gap-2">
                        <div>
                          <div className="font-semibold text-[#101C2B]">{sc.label}</div>
                          <div className="text-[10.5px] text-[#5C6B7C]">{sc.scope} · Saved {sc.savedAt}</div>
                        </div>
                        <button
                          type="button"
                          onClick={() => handleDeleteSaved(sc.id)}
                          aria-label={`Delete ${sc.label}`}
                          className="text-[#687789] hover:text-[#B34040]"
                        >
                          <Trash2 className="h-3.5 w-3.5" />
                        </button>
                      </div>
                      <div className="mt-2 flex justify-between tabular-nums">
                        <span className="text-[#5C6B7C]">Post-Fixed CM</span>
                        <span className={cn("font-semibold", sc.cmAfter < -0.05 ? "text-[#B34040]" : "text-[#216B53]")}>
                          {formatInr(sc.cmAfter, 0)}
                        </span>
                      </div>
                      <div className="flex justify-between tabular-nums">
                        <span className="text-[#5C6B7C]">Intervention RMS</span>
                        <span className="font-medium">{formatPct(sc.interventionPct, 2)}</span>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {/* ── TAB E: MARKET ALLOCATION (PORTFOLIO) ─────────────────────────── */}
        {tab === "portfolio" && (
          <div className="p-5 space-y-5">
            <SectionHeader
              eyebrow="Conditional Store-Portfolio Evaluator"
              title="Operating Store Configurations (Scenario Analysis Only)"
              subtitle="Never assumes fixed costs are 100% avoidable or demand transfers automatically. Geographic/catchment capacity data are unavailable."
            />

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 border border-[#DDD9CE] bg-[#F4F3EF]/45 p-4 text-[12px]">
              <label className="block">
                <div className="flex justify-between mb-1">
                  <span className="font-semibold text-[#101C2B]">Avoidable Fixed Cost %</span>
                  <span className="tabular-nums font-semibold text-[#825D1F]">{avoidablePct}%</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={100}
                  step={5}
                  value={avoidablePct}
                  onChange={(e) => setAvoidablePct(Number(e.target.value))}
                  className="w-full inst-slider"
                />
                <div className="text-[10.5px] text-[#5C6B7C] mt-1">Illustrative share of paused store fixed cost saved</div>
              </label>

              <label className="block">
                <div className="flex justify-between mb-1">
                  <span className="font-semibold text-[#101C2B]">Same-City Demand Transfer %</span>
                  <span className="tabular-nums font-semibold text-[#825D1F]">{transferPct}%</span>
                </div>
                <input
                  type="range"
                  min={0}
                  max={100}
                  step={5}
                  value={transferPct}
                  onChange={(e) => setTransferPct(Number(e.target.value))}
                  className="w-full inst-slider"
                />
                <div className="text-[10.5px] text-[#5C6B7C] mt-1">Conservative default 0% (no automatic transfer)</div>
              </label>

              <label className="block">
                <span className="font-semibold text-[#101C2B] block mb-1">Optional Capacity Cap (orders/sn)</span>
                <input
                  type="number"
                  min={1}
                  placeholder="Unlimited (not documented)"
                  value={capacityCap}
                  onChange={(e) => setCapacityCap(e.target.value)}
                  className="w-full border border-[#DDD9CE] bg-white px-2.5 py-1.5 text-[12px] tabular-nums"
                />
              </label>
            </div>

            <div>
              <div className="eyebrow text-[#5C6B7C] mb-2">
                Custom Active Stores ({activeStores.length} / {baseData.scopes.stores.length})
              </div>
              <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-8 gap-2 text-[11px]">
                {baseData.scopes.stores.map((s) => {
                  const checked = activeStores.includes(s.store_id);
                  return (
                    <button
                      key={s.store_id}
                      type="button"
                      onClick={() => toggleStore(s.store_id)}
                      className={cn(
                        "border px-2 py-1.5 text-left transition-colors",
                        checked
                          ? "border-[#101C2B] bg-[#101C2B] text-white"
                          : "border-[#DDD9CE] bg-white text-[#5C6B7C] hover:border-[#101C2B]/40"
                      )}
                    >
                      <div className="font-semibold">{s.store_id}</div>
                      <div className={cn("text-[10px]", checked ? "text-[#DFD0B4]" : "text-[#687789]")}>{s.city}</div>
                    </button>
                  );
                })}
              </div>
            </div>

            {portfolioQ.isLoading ? (
              <PageLoading rows={1} />
            ) : portfolioQ.data ? (
              <div className="overflow-x-auto border border-[#DDD9CE]">
                <table className="w-full text-[12px]">
                  <thead className="bg-[#F4F3EF] text-[#5C6B7C] uppercase text-[10.5px] tracking-[0.05em]">
                    <tr>
                      <th className="px-3 py-2 text-left font-semibold">Configuration</th>
                      <th className="px-3 py-2 text-right font-semibold">Active</th>
                      <th className="px-3 py-2 text-right font-semibold">Cities</th>
                      <th className="px-3 py-2 text-right font-semibold">Order Cov.</th>
                      <th className="px-3 py-2 text-right font-semibold">Avoided Fixed</th>
                      <th className="px-3 py-2 text-right font-semibold">Lost Var. CM</th>
                      <th className="px-3 py-2 text-right font-semibold">Portfolio CM</th>
                      <th className="px-3 py-2 text-right font-semibold">Δ vs All 16</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#ECE9E1] tabular-nums">
                    {[...(portfolioQ.data.custom ? [portfolioQ.data.custom] : []), ...portfolioQ.data.presets].map((p) => (
                      <tr key={p.config_name} className="hover:bg-[#F4F3EF]/40">
                        <td className="px-3 py-2 font-semibold text-[#101C2B]">{p.config_name}</td>
                        <td className="px-3 py-2 text-right">{p.active_stores_count}</td>
                        <td className="px-3 py-2 text-right">{p.cities_covered}/{p.cities_total}</td>
                        <td className="px-3 py-2 text-right">{formatPct(p.order_coverage_pct, 1)}</td>
                        <td className="px-3 py-2 text-right text-[#216B53]">{formatInrCompact(p.avoided_fixed_cost_inr)}</td>
                        <td className="px-3 py-2 text-right text-[#B34040]">{formatInrCompact(p.lost_variable_cm_inr)}</td>
                        <td className={cn("px-3 py-2 text-right font-semibold", p.portfolio_cm_after_inr < 0 ? "text-[#B34040]" : "text-[#216B53]")}>
                          {formatInrCompact(p.portfolio_cm_after_inr)}
                        </td>
                        <td className={cn("px-3 py-2 text-right font-semibold", p.delta_cm_vs_all16_inr > 0 ? "text-[#216B53]" : p.delta_cm_vs_all16_inr < 0 ? "text-[#B34040]" : "text-[#5C6B7C]")}>
                          {formatInrCompact(p.delta_cm_vs_all16_inr, true)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : null}
          </div>
        )}

        {/* ── TAB F: DECISION EVIDENCE ─────────────────────────────────────── */}
        {tab === "evidence" && (
          <div className="p-5 space-y-5">
            <SectionHeader
              eyebrow="Solver Details, Experiment Evidence & Limitations"
              title="Transparency & Scientific Disclosures"
            />
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-[12px]">
              <div className="border border-[#DDD9CE] p-4 space-y-2">
                <div className="eyebrow text-[#825D1F]">Nonlinear Solver Specification</div>
                <div><strong>Method:</strong> {sol?.solver_method ?? "Multi-start SLSQP"}</div>
                <div><strong>Formulation:</strong> <code className="text-[11px] bg-[#F4F3EF] px-1">{sol?.objective_formula ?? "—"}</code></div>
                <p className="text-[#5C6B7C] leading-relaxed">{sol?.optimality_note}</p>
                {baseData.forecast_meta.historical_origin_notice && (
                  <p className="text-[#73521A] bg-[#F8F2E6] border border-[#E4D2B0] p-2 text-[11.5px]">
                    <strong>Phase 8A Forecast Note:</strong> {baseData.forecast_meta.historical_origin_notice}
                  </p>
                )}
              </div>

              <div className="border border-[#DDD9CE] p-4 space-y-2">
                <div className="eyebrow text-[#825D1F]">Validated A/B Experiment Evidence (42,000 ITT)</div>
                <div className="space-y-1.5 tabular-nums">
                  {Object.values(baseData.experiment_evidence.key_tests ?? {}).map((t) => (
                    <div key={t.metric} className="flex justify-between gap-2 border-b border-[#ECE9E1] pb-1">
                      <span className="text-[#26384A] truncate">{t.label}</span>
                      <span className="font-medium shrink-0">
                        Δ {formatDecimal(t.abs_diff, 3, true)} (p={t.adj_p_display ?? t.raw_p_display})
                      </span>
                    </div>
                  ))}
                </div>
                <ul className="list-disc pl-4 text-[11px] text-[#5C6B7C] space-y-0.5 pt-1">
                  {(baseData.experiment_evidence.caveats ?? []).map((c, i) => (
                    <li key={i}>{c}</li>
                  ))}
                </ul>
              </div>
            </div>

            {solveResult?.stress_test && (
              <div>
                <div className="eyebrow text-[#5C6B7C] mb-2">
                  Robustness Stress Matrix — {solveResult.stress_test.label} ({solveResult.stress_test.scenarios_viable_count}/{solveResult.stress_test.scenarios_total} viable; NOT statistical probabilities)
                </div>
                <div className="overflow-x-auto border border-[#DDD9CE]">
                  <table className="w-full text-[11.5px] tabular-nums">
                    <thead className="bg-[#F4F3EF] text-[#5C6B7C] uppercase text-[10px]">
                      <tr>
                        <th className="px-3 py-1.5 text-left">Shock Scenario</th>
                        <th className="px-3 py-1.5 text-center">Refund</th>
                        <th className="px-3 py-1.5 text-right">Post-Fixed CM</th>
                        <th className="px-3 py-1.5 text-right">CM / Order</th>
                        <th className="px-3 py-1.5 text-center">Status</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#ECE9E1]">
                      {solveResult.stress_test.results.map((r) => (
                        <tr key={r.stress_id}>
                          <td className="px-3 py-1.5 font-medium text-[#101C2B]">{r.label}</td>
                          <td className="px-3 py-1.5 text-center">{r.refund_scenario}</td>
                          <td className={cn("px-3 py-1.5 text-right font-semibold", r.cm_after_store < -0.05 ? "text-[#B34040]" : "text-[#216B53]")}>
                            {formatInr(r.cm_after_store, 0)}
                          </td>
                          <td className="px-3 py-1.5 text-right">{formatInr(r.cm_per_order, 2)}</td>
                          <td className="px-3 py-1.5 text-center">
                            <Badge tone={r.viable ? "positive" : "negative"}>{r.viable ? "Viable" : "Deficit"}</Badge>
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        )}
      </Sheet>
    </div>
  );
}
export default StrategyOptimizerPage;
