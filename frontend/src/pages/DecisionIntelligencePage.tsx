import { useEffect, useRef, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  AlertTriangle,
  Bookmark,
  CheckCircle2,
  Download,
  FileText,
  Printer,
  ShieldAlert,
  SlidersHorizontal,
} from "lucide-react";
import type { EChartsOption } from "echarts";
import { EChart } from "../components/EChart";
import { Badge } from "../components/ui";
import { api } from "../services/api";
import { cn, formatInr, formatInrCompact, formatPct } from "../services/format";
import type {
  DecisionMatrixRow,
  DecisionProfileId,
  DecisionResponse,
  RefundScenario,
} from "../types/api";

type TabId = "executive" | "drivers" | "strategies" | "risk" | "markets" | "roadmap";

const TABS: { id: TabId; label: string }[] = [
  { id: "executive", label: "Executive Decision" },
  { id: "drivers", label: "Financial Drivers" },
  { id: "strategies", label: "Strategy Comparison" },
  { id: "risk", label: "Risk & Counterfactuals" },
  { id: "markets", label: "Market & Store Actions" },
  { id: "roadmap", label: "Execution Roadmap" },
];

const SNAPSHOT_KEY = "nightowl_di_snapshots_v1";

interface SavedSnapshot {
  id: string;
  savedAt: string;
  label: string;
  response: DecisionResponse;
}

const DEFAULT_WEIGHTS: Record<string, number> = {
  base_cm_after: 0.3,
  downside_worst_case_cm: 0.25,
  intervention_feasibility: 0.1,
  stress_survival: 0.15,
  geographic_coverage: 0.05,
  refund_resilience: 0.15,
};

const WEIGHT_LABELS: Record<string, string> = {
  base_cm_after: "Base CM",
  downside_worst_case_cm: "Worst-Case CM",
  intervention_feasibility: "Low Intervention",
  stress_survival: "Stress Survival",
  geographic_coverage: "Coverage",
  refund_resilience: "Refund Resilience",
};

function statusTone(status: string): "positive" | "warning" | "negative" | "neutral" {
  if (status === "PROCEED_TO_CONTROLLED_PILOT") return "positive";
  if (status === "CONDITIONAL_APPROVAL" || status === "HOLD_AND_VALIDATE") return "warning";
  if (status === "NOT_FEASIBLE_UNDER_CONSTRAINTS" || status === "REDESIGN_REQUIRED") return "negative";
  return "neutral";
}

function downloadText(text: string, filename: string, mime: string) {
  const blob = new Blob([text], { type: mime });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  document.body.removeChild(a);
  URL.revokeObjectURL(url);
}

export function DecisionIntelligencePage() {
  const [tab, setTab] = useState<TabId>("executive");
  const [scopeLevel, setScopeLevel] = useState<"overall" | "city" | "store">("overall");
  const [entityId, setEntityId] = useState<string>("");
  const [scenario, setScenario] = useState<RefundScenario>("A");
  const [objective, setObjective] = useState<string>("achieve_break_even");
  const [profile, setProfile] = useState<DecisionProfileId>("cfo");
  const [useCustomWeights, setUseCustomWeights] = useState(false);
  const [customWeights, setCustomWeights] = useState<Record<string, number>>(DEFAULT_WEIGHTS);
  const [requireBE, setRequireBE] = useState(false);
  const [lockVolume, setLockVolume] = useState(false);
  const [maxIntervention, setMaxIntervention] = useState<string>("");
  const [avoidablePct, setAvoidablePct] = useState(70);
  const [transferPct, setTransferPct] = useState(0);
  const [showControls, setShowControls] = useState(false);
  const [showEvidence, setShowEvidence] = useState(false);
  const [selectedStrategy, setSelectedStrategy] = useState<DecisionMatrixRow | null>(null);
  const [riskFilter, setRiskFilter] = useState<string>("ALL");

  const [data, setData] = useState<DecisionResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [snapshots, setSnapshots] = useState<SavedSnapshot[]>(() => {
    try {
      const raw = localStorage.getItem(SNAPSHOT_KEY);
      return raw ? (JSON.parse(raw) as SavedSnapshot[]) : [];
    } catch {
      return [];
    }
  });

  const reqSeqRef = useRef(0);
  const abortRef = useRef<AbortController | null>(null);

  const capsQuery = useQuery({
    queryKey: ["decision-capabilities"],
    queryFn: api.decisionCapabilities,
    staleTime: 60 * 60 * 1000,
  });

  const runAnalysis = async () => {
    abortRef.current?.abort();
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    const seq = ++reqSeqRef.current;
    setLoading(true);
    setError(null);
    try {
      const payload: Record<string, unknown> = {
        scope_level: scopeLevel,
        entity_id: scopeLevel === "overall" ? null : entityId || null,
        refund_scenario: scenario,
        objective,
        profile,
        custom_weights: useCustomWeights ? customWeights : null,
        hard_constraints: {
          require_break_even: requireBE,
          lock_orders_per_store_night: lockVolume,
          max_intervention_pct_rms: maxIntervention.trim() ? Number(maxIntervention) : null,
        },
        avoidable_fixed_cost_pct: avoidablePct,
        demand_transfer_pct: transferPct,
        include_driver_attribution: true,
        include_ranking_sensitivity: true,
        include_forecast_importance: false,
      };
      const res = await api.decisionAnalyze(payload, ctrl.signal);
      if (seq !== reqSeqRef.current) return;
      setData(res);
      setSelectedStrategy(res.decision_matrix[0] ?? null);
    } catch (e) {
      if (ctrl.signal.aborted || seq !== reqSeqRef.current) return;
      setError(e instanceof Error ? e.message : "Failed to run decision analysis");
    } finally {
      if (seq === reqSeqRef.current) setLoading(false);
    }
  };

  useEffect(() => {
    if (scopeLevel !== "overall" && !entityId) {
      const first =
        scopeLevel === "city"
          ? capsQuery.data?.scopes.cities[0]
          : capsQuery.data?.scopes.stores[0]?.store_id;
      if (first) {
        setEntityId(first);
        return;
      }
    }
    void runAnalysis();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scopeLevel, entityId, scenario, objective, profile, requireBE, lockVolume, avoidablePct, transferPct]);

  const handleProfileChange = (pid: DecisionProfileId) => {
    setProfile(pid);
    setUseCustomWeights(false);
    const p = capsQuery.data?.profiles.find((x) => x.id === pid);
    if (p) setCustomWeights(p.weights);
  };

  const handleSaveSnapshot = () => {
    if (!data) return;
    const snap: SavedSnapshot = {
      id: data.request_id,
      savedAt: new Date().toLocaleString(),
      label: `${data.profile_meta.id.toUpperCase()} · Scen ${data.scope_meta.refund_scenario} · ${data.recommended_strategy_label}`,
      response: data,
    };
    const next = [snap, ...snapshots].slice(0, 6);
    setSnapshots(next);
    try {
      localStorage.setItem(SNAPSHOT_KEY, JSON.stringify(next));
    } catch {
      // ignore quota errors
    }
  };

  const handleExport = async (
    fmt: "markdown" | "html" | "json" | "strategy_csv" | "risk_csv" | "action_csv"
  ) => {
    if (!data) return;
    const txt = await api.decisionExport(fmt, data);
    if (fmt === "html") {
      const w = window.open("", "_blank");
      if (w) {
        w.document.open();
        w.document.write(txt);
        w.document.close();
        w.print();
      }
      return;
    }
    const ext = fmt === "markdown" ? "md" : fmt === "json" ? "json" : "csv";
    const mime = fmt === "markdown" ? "text/markdown" : fmt === "json" ? "application/json" : "text/csv";
    downloadText(txt, `${data.request_id}_${fmt}.${ext}`, mime);
  };

  const waterfallOpt: EChartsOption | null = data?.driver_analysis
    ? (() => {
        const wf = data.driver_analysis.waterfall.filter((s) => s.kind !== "subtotal" && s.kind !== "total");
        return {
          tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
          grid: { left: 16, right: 16, top: 24, bottom: 56, containLabel: true },
          xAxis: {
            type: "category",
            data: wf.map((w) => w.label.replace(" (22% × GMV)", "").replace(" (22% × Disc.)", "")),
            axisLabel: { rotate: 18, color: "#475569", fontSize: 10 },
          },
          yAxis: {
            type: "value",
            axisLabel: { color: "#475569", formatter: (v: number) => `₹${(v / 100000).toFixed(1)}L` },
          },
          series: [
            {
              type: "bar",
              data: wf.map((w) => ({
                value: w.amount,
                itemStyle: { color: w.amount >= 0 ? "#216B53" : "#B34040" },
              })),
            },
          ],
        };
      })()
    : null;

  const shapleyOpt: EChartsOption | null = data?.driver_analysis?.shapley_financial_bridge
    ? (() => {
        const comps = data.driver_analysis.shapley_financial_bridge.components;
        return {
          tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
          grid: { left: 16, right: 20, top: 18, bottom: 24, containLabel: true },
          xAxis: {
            type: "value",
            axisLabel: { color: "#475569", formatter: (v: number) => `₹${(v / 1000).toFixed(0)}k` },
          },
          yAxis: { type: "category", data: comps.map((c) => c.label), axisLabel: { color: "#1E293B", fontSize: 11 } },
          series: [
            {
              type: "bar",
              data: comps.map((c) => ({
                value: c.contribution_inr,
                itemStyle: { color: c.contribution_inr >= 0 ? "#216B53" : "#B34040" },
              })),
            },
          ],
        };
      })()
    : null;

  const compareOpt: EChartsOption | null = data?.decision_matrix?.length
    ? {
        tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
        legend: { top: 0, textStyle: { color: "#475569", fontSize: 11 } },
        grid: { left: 16, right: 16, top: 34, bottom: 52, containLabel: true },
        xAxis: {
          type: "category",
          data: data.decision_matrix.map((r) => r.label.replace(" (Unchanged Operations)", "").slice(0, 22)),
          axisLabel: { rotate: 16, color: "#475569", fontSize: 10 },
        },
        yAxis: {
          type: "value",
          axisLabel: { color: "#475569", formatter: (v: number) => `₹${(v / 100000).toFixed(1)}L` },
        },
        series: [
          {
            name: "Base CM",
            type: "bar",
            itemStyle: { color: "#101C2B" },
            data: data.decision_matrix.map((r) => r.base_cm_after ?? 0),
          },
          {
            name: "Worst-Case Shock CM",
            type: "bar",
            itemStyle: { color: "#B34040" },
            data: data.decision_matrix.map((r) => r.worst_case_cm_inr ?? 0),
          },
          {
            name: "Max Regret",
            type: "bar",
            itemStyle: { color: "#946C29" },
            data: data.decision_matrix.map((r) => r.max_regret_inr ?? 0),
          },
        ],
      }
    : null;

  return (
    <div className="space-y-5">
      {/* Masthead */}
      <div className="rounded-lg border border-[#1E3044] bg-[#101C2B] px-6 py-5 text-[#F4F3EF]">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex flex-wrap items-center gap-2 text-[11px] uppercase tracking-[0.14em] text-[#C7AD80]">
              <span>Phase 8D</span>
              <span>·</span>
              <span>Explainable Decision Intelligence</span>
              <span>·</span>
              <span>Cutoff {data?.data_cutoff ?? "2026-11-22 IST"}</span>
            </div>
            <h1 className="text-xl font-semibold tracking-tight text-white">
              Management Decision &amp; Strategy Evaluation Workspace
            </h1>
            <p className="max-w-3xl text-xs text-slate-300">
              Combines validated historical unit economics, exact Shapley accounting attribution, ITT experiment evidence,
              Phase 8A demand forecasts, Phase 8B constrained optimization, MCDA scoring, and minimax regret.
              Human executive approval is always required.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setShowControls((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded border border-white/20 bg-white/10 px-3 py-1.5 text-xs font-medium text-white hover:bg-white/15"
            >
              <SlidersHorizontal className="h-3.5 w-3.5" />
              Constraints &amp; Weights
            </button>
            <button
              type="button"
              onClick={() => setShowEvidence((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded border border-[#C7AD80]/50 px-3 py-1.5 text-xs font-medium text-[#C7AD80] hover:bg-[#C7AD80]/10"
            >
              Evidence ({data?.evidence_items.length ?? 0})
            </button>
            <button
              type="button"
              onClick={handleSaveSnapshot}
              disabled={!data}
              className="inline-flex items-center gap-1.5 rounded border border-white/20 px-3 py-1.5 text-xs font-medium text-white hover:bg-white/10 disabled:opacity-40"
            >
              <Bookmark className="h-3.5 w-3.5" />
              Save
            </button>
          </div>
        </div>

        {/* Shared Controls Bar */}
        <div className="mt-4 grid grid-cols-1 gap-3 border-t border-white/10 pt-4 sm:grid-cols-2 lg:grid-cols-5">
          <label className="text-[11px] text-slate-300">
            Scope
            <select
              aria-label="Decision scope"
              value={scopeLevel}
              onChange={(e) => {
                const v = e.target.value as "overall" | "city" | "store";
                setScopeLevel(v);
                setEntityId("");
              }}
              className="mt-1 w-full rounded border border-white/20 bg-[#17283D] px-2.5 py-1.5 text-xs text-white"
            >
              <option value="overall">All 4 Markets (16 Stores)</option>
              <option value="city">City Level</option>
              <option value="store">Store Level</option>
            </select>
          </label>
          {scopeLevel !== "overall" ? (
            <label className="text-[11px] text-slate-300">
              {scopeLevel === "city" ? "City" : "Store"}
              <select
                aria-label="Decision entity"
                value={entityId}
                onChange={(e) => setEntityId(e.target.value)}
                className="mt-1 w-full rounded border border-white/20 bg-[#17283D] px-2.5 py-1.5 text-xs text-white"
              >
                {scopeLevel === "city"
                  ? capsQuery.data?.scopes.cities.map((c) => <option key={c} value={c}>{c}</option>)
                  : capsQuery.data?.scopes.stores.map((s) => (
                      <option key={s.store_id} value={s.store_id}>{s.store_id} ({s.city})</option>
                    ))}
              </select>
            </label>
          ) : (
            <label className="text-[11px] text-slate-300">
              Objective
              <select
                aria-label="Decision objective"
                value={objective}
                onChange={(e) => setObjective(e.target.value)}
                className="mt-1 w-full rounded border border-white/20 bg-[#17283D] px-2.5 py-1.5 text-xs text-white"
              >
                {(capsQuery.data?.objectives ?? [{ id: "achieve_break_even", label: "Achieve Break-Even" }]).map((o) => (
                  <option key={o.id} value={o.id}>{o.label}</option>
                ))}
              </select>
            </label>
          )}
          <label className="text-[11px] text-slate-300">
            Management Profile
            <select
              aria-label="Management profile"
              value={profile}
              onChange={(e) => handleProfileChange(e.target.value as DecisionProfileId)}
              className="mt-1 w-full rounded border border-white/20 bg-[#17283D] px-2.5 py-1.5 text-xs text-white"
            >
              <option value="cfo">CFO — Capital Preservation</option>
              <option value="coo">COO — Feasibility</option>
              <option value="growth">Growth — Market Reach</option>
              <option value="balanced">Balanced Committee</option>
            </select>
          </label>
          <label className="text-[11px] text-slate-300">
            Refund Scenario
            <select
              aria-label="Refund scenario"
              value={scenario}
              onChange={(e) => setScenario(e.target.value as RefundScenario)}
              className="mt-1 w-full rounded border border-white/20 bg-[#17283D] px-2.5 py-1.5 text-xs text-white"
            >
              <option value="A">Scenario A (0% Reversal)</option>
              <option value="B">Scenario B (22% Reversal)</option>
              <option value="C">Scenario C (100% Stress)</option>
            </select>
          </label>
          <div className="flex items-end gap-1.5">
            <button
              type="button"
              onClick={() => void handleExport("markdown")}
              disabled={!data}
              className="inline-flex flex-1 items-center justify-center gap-1 rounded border border-white/20 bg-white/5 px-2 py-1.5 text-[11px] text-white hover:bg-white/15 disabled:opacity-40"
              title="Export Markdown Brief"
            >
              <FileText className="h-3.5 w-3.5" /> MD
            </button>
            <button
              type="button"
              onClick={() => void handleExport("strategy_csv")}
              disabled={!data}
              className="inline-flex flex-1 items-center justify-center gap-1 rounded border border-white/20 bg-white/5 px-2 py-1.5 text-[11px] text-white hover:bg-white/15 disabled:opacity-40"
              title="Export Strategy Matrix CSV"
            >
              <Download className="h-3.5 w-3.5" /> CSV
            </button>
            <button
              type="button"
              onClick={() => void handleExport("html")}
              disabled={!data}
              className="inline-flex flex-1 items-center justify-center gap-1 rounded border border-white/20 bg-white/5 px-2 py-1.5 text-[11px] text-white hover:bg-white/15 disabled:opacity-40"
              title="Print-to-PDF"
            >
              <Printer className="h-3.5 w-3.5" /> PDF
            </button>
          </div>
        </div>

        {/* Expandable Constraints & Custom Weights */}
        {showControls && (
          <div className="mt-4 rounded border border-white/15 bg-[#162538] p-4 text-xs">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
              <div className="space-y-2.5">
                <div className="font-semibold uppercase tracking-wider text-[#C7AD80] text-[10px]">
                  Hard Constraints (Excluded Before Ranking)
                </div>
                <label className="flex items-center gap-2">
                  <input type="checkbox" checked={requireBE} onChange={(e) => setRequireBE(e.target.checked)} />
                  <span>Require break-even (CM &gt;= ₹0)</span>
                </label>
                <label className="flex items-center gap-2">
                  <input type="checkbox" checked={lockVolume} onChange={(e) => setLockVolume(e.target.checked)} />
                  <span>Lock order volume flat (no growth assumed)</span>
                </label>
                <label className="block">
                  <span className="text-slate-300">Max Intervention (% RMS, optional)</span>
                  <input
                    type="number"
                    min={0}
                    max={500}
                    value={maxIntervention}
                    onChange={(e) => setMaxIntervention(e.target.value)}
                    placeholder="e.g. 20"
                    className="mt-1 w-32 rounded border border-white/20 bg-[#101C2B] px-2 py-1 text-xs text-white"
                  />
                </label>
                <div className="flex items-center gap-2 pt-1">
                  <button
                    type="button"
                    onClick={() => void runAnalysis()}
                    className="rounded border border-[#C7AD80]/60 bg-[#C7AD80] px-3 py-1.5 text-xs font-semibold text-[#101C2B] hover:bg-[#d5bf97]"
                  >
                    Apply &amp; Re-Evaluate
                  </button>
                </div>
              </div>
              <div className="space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-semibold uppercase tracking-wider text-[#C7AD80] text-[10px]">
                    Preference Weights (Management Judgment)
                  </span>
                  <label className="flex items-center gap-1.5 text-[11px] text-slate-300">
                    <input type="checkbox" checked={useCustomWeights} onChange={(e) => setUseCustomWeights(e.target.checked)} />
                    Custom
                  </label>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  {Object.keys(WEIGHT_LABELS).map((k) => (
                    <label key={k} className="block text-[11px]">
                      <div className="flex justify-between text-slate-300">
                        <span>{WEIGHT_LABELS[k]}</span>
                        <span className="tabular-nums">{((customWeights[k] ?? 0) * 100).toFixed(0)}%</span>
                      </div>
                      <input
                        type="range"
                        min={0}
                        max={1}
                        step={0.05}
                        disabled={!useCustomWeights}
                        value={customWeights[k] ?? 0}
                        onChange={(e) => setCustomWeights((prev) => ({ ...prev, [k]: Number(e.target.value) }))}
                        className="w-full accent-[#C7AD80]"
                      />
                    </label>
                  ))}
                </div>
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Tabs */}
      <div className="flex flex-wrap gap-1 border-b border-[#DCD8CF]" role="tablist" aria-label="Decision Intelligence views">
        {TABS.map((t) => (
          <button
            key={t.id}
            role="tab"
            type="button"
            aria-selected={tab === t.id}
            onClick={() => setTab(t.id)}
            className={cn(
              "px-4 py-2.5 text-xs font-medium transition-colors border-b-2 -mb-px whitespace-nowrap",
              tab === t.id
                ? "border-[#101C2B] text-[#101C2B] bg-white/70"
                : "border-transparent text-[#687789] hover:text-[#101C2B]"
            )}
          >
            {t.label}
          </button>
        ))}
      </div>

      {error && (
        <div className="rounded border border-[#B34040]/40 bg-[#B34040]/10 px-4 py-3 text-xs text-[#7E2424]">
          Error running decision analysis: {error}
        </div>
      )}

      {loading && !data ? (
        <div className="space-y-3">
          <div className="h-28 w-full animate-pulse rounded border border-[#DDD9CE] bg-white/70" />
          <div className="h-64 w-full animate-pulse rounded border border-[#DDD9CE] bg-white/70" />
        </div>
      ) : data ? (
        <div className={cn("space-y-5", loading && "opacity-70 transition-opacity")}>
          {/* TAB 1: EXECUTIVE DECISION */}
          {tab === "executive" && (
            <div className="space-y-5">
              <div className="rounded-lg border border-[#DDD9CE] bg-white p-5">
                <div className="flex flex-wrap items-center justify-between gap-3">
                  <div className="flex flex-wrap items-center gap-2">
                    <Badge tone={statusTone(data.status)}>{data.status_label}</Badge>
                    <Badge tone="neutral">Human Approval Required</Badge>
                    <span className="text-[11px] text-[#687789] tabular-nums">ID: {data.request_id}</span>
                  </div>
                  <div className="text-[11px] text-[#687789]">
                    Profile: <strong className="text-[#101C2B]">{data.profile_meta.label}</strong>
                  </div>
                </div>
                <h2 className="mt-3 text-lg font-semibold text-[#101C2B]">{data.recommended_strategy_label}</h2>
                <p className="mt-1 text-xs text-[#334155]">{data.recommendation_headline}</p>

                <div className="mt-4 grid grid-cols-2 gap-3 border-t border-[#EAE6DD] pt-4 lg:grid-cols-4">
                  <div>
                    <div className="text-[10px] uppercase tracking-wider text-[#687789]">Baseline Night CM</div>
                    <div className="mt-0.5 text-lg font-semibold tabular-nums text-[#B34040]">
                      {formatInr(Number(data.baseline_financials.cm_after_store ?? 0))}
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] uppercase tracking-wider text-[#687789]">Continuous BE Density</div>
                    <div className="mt-0.5 text-lg font-semibold tabular-nums text-[#101C2B]">
                      {Number(data.baseline_financials.break_even_orders_continuous ?? 0).toFixed(2)} / sn
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] uppercase tracking-wider text-[#687789]">Refund Span (A → C)</div>
                    <div className="mt-0.5 text-lg font-semibold tabular-nums text-[#946C29]">
                      {formatInr(Number(data.baseline_financials.refund_exposure_gap_inr ?? 0))}
                    </div>
                  </div>
                  <div>
                    <div className="text-[10px] uppercase tracking-wider text-[#687789]">Feasible / Excluded</div>
                    <div className="mt-0.5 text-lg font-semibold tabular-nums text-[#101C2B]">
                      {data.decision_matrix.length} / {data.excluded_alternatives.length}
                    </div>
                  </div>
                </div>
              </div>

              {/* 7-part Explanation Contract */}
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-3">
                <div className="rounded-lg border border-[#DDD9CE] bg-white p-4">
                  <div className="text-[10px] font-semibold uppercase tracking-wider text-[#687789]">1. What Happened</div>
                  <p className="mt-2 text-xs leading-relaxed text-[#1E293B]">{data.explanation.what_happened}</p>
                </div>
                <div className="rounded-lg border border-[#DDD9CE] bg-white p-4">
                  <div className="text-[10px] font-semibold uppercase tracking-wider text-[#687789]">2. Why It Happened</div>
                  <p className="mt-2 text-xs leading-relaxed text-[#1E293B]">{data.explanation.why_it_happened}</p>
                </div>
                <div className="rounded-lg border border-[#DDD9CE] bg-white p-4">
                  <div className="text-[10px] font-semibold uppercase tracking-wider text-[#687789]">3. Why Not Alternatives</div>
                  <p className="mt-2 text-xs leading-relaxed text-[#1E293B]">{data.explanation.why_not_alternatives}</p>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <div className="rounded-lg border border-[#DDD9CE] bg-white p-4 space-y-2">
                  <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#216B53]">
                    <CheckCircle2 className="h-3.5 w-3.5" /> 4. What Must Be True
                  </div>
                  <ul className="list-disc pl-4 text-xs space-y-1.5 text-[#334155]">
                    {data.explanation.what_must_be_true.map((x, i) => <li key={i}>{x}</li>)}
                  </ul>
                </div>
                <div className="rounded-lg border border-[#DDD9CE] bg-white p-4 space-y-2">
                  <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#B34040]">
                    <ShieldAlert className="h-3.5 w-3.5" /> 5. What Could Go Wrong
                  </div>
                  <ul className="list-disc pl-4 text-xs space-y-1.5 text-[#334155]">
                    {data.explanation.what_could_go_wrong.map((x, i) => <li key={i}>{x}</li>)}
                  </ul>
                </div>
                <div className="rounded-lg border border-[#DDD9CE] bg-white p-4 space-y-2">
                  <div className="flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-[#946C29]">
                    <AlertTriangle className="h-3.5 w-3.5" /> 6. What Would Change the Decision
                  </div>
                  <ul className="list-disc pl-4 text-xs space-y-1.5 text-[#334155]">
                    {data.explanation.what_would_change_decision.map((x, i) => <li key={i}>{x}</li>)}
                  </ul>
                </div>
                <div className="rounded-lg border border-[#DDD9CE] bg-white p-4 space-y-2">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-[#101C2B]">7. What To Do Next</div>
                  <ul className="list-disc pl-4 text-xs space-y-1.5 text-[#334155]">
                    {data.explanation.what_to_do_next.map((x, i) => <li key={i}>{x}</li>)}
                  </ul>
                </div>
              </div>
            </div>
          )}

          {/* TAB 2: FINANCIAL DRIVERS */}
          {tab === "drivers" && data.driver_analysis && (
            <div className="space-y-5">
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                <div className="rounded-lg border border-[#DDD9CE] bg-white p-4">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-[#101C2B]">
                    Contribution Waterfall Components (Scen {data.scope_meta.refund_scenario})
                  </h3>
                  <p className="text-[11px] text-[#687789]">Additive bridge excluding corporate overhead (not net profit).</p>
                  {waterfallOpt && <div className="mt-2 h-64"><EChart option={waterfallOpt} height={256} /></div>}
                </div>
                <div className="rounded-lg border border-[#DDD9CE] bg-white p-4">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-[#101C2B]">
                    Exact Shapley Financial Bridge (Non-ML Decomposition)
                  </h3>
                  <p className="text-[11px] text-[#687789]">
                    64-coalition exact accounting attribution to top strategy · Reconciliation error:{" "}
                    <span className="font-mono">₹{data.driver_analysis.shapley_financial_bridge?.reconciliation_error_inr.toFixed(6) ?? "0"}</span>
                  </p>
                  {shapleyOpt ? (
                    <div className="mt-2 h-64"><EChart option={shapleyOpt} height={256} /></div>
                  ) : (
                    <p className="mt-8 text-xs text-[#687789]">No feasible recommended alternative to bridge.</p>
                  )}
                </div>
              </div>

              <div className="rounded-lg border border-[#DDD9CE] bg-white overflow-x-auto">
                <div className="border-b border-[#EAE6DD] px-4 py-3 text-xs font-semibold text-[#101C2B]">
                  Local Driver Leverage (±10% Change &amp; Unit Step Impact)
                </div>
                <table className="w-full text-xs">
                  <thead className="bg-[#F4F3EF] text-[10px] uppercase tracking-wider text-[#687789]">
                    <tr>
                      <th className="px-4 py-2 text-left">Driver</th>
                      <th className="px-4 py-2 text-right">Baseline</th>
                      <th className="px-4 py-2 text-right">ΔCM (+10%)</th>
                      <th className="px-4 py-2 text-right">ΔCM (−10%)</th>
                      <th className="px-4 py-2 text-left">Unit Step</th>
                      <th className="px-4 py-2 text-right">ΔCM (Unit)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EAE6DD] tabular-nums">
                    {data.driver_analysis.local_sensitivities.map((s) => (
                      <tr key={s.driver}>
                        <td className="px-4 py-2 font-medium text-[#101C2B]">{s.label}</td>
                        <td className="px-4 py-2 text-right">{s.baseline_value.toFixed(2)}</td>
                        <td className={cn("px-4 py-2 text-right font-medium", s.cm_delta_plus_10pct_inr >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
                          {formatInr(s.cm_delta_plus_10pct_inr)}
                        </td>
                        <td className={cn("px-4 py-2 text-right", s.cm_delta_minus_10pct_inr >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
                          {formatInr(s.cm_delta_minus_10pct_inr)}
                        </td>
                        <td className="px-4 py-2 text-[#687789]">{s.unit_step_label}</td>
                        <td className={cn("px-4 py-2 text-right", s.cm_delta_unit_step_inr >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
                          {formatInr(s.cm_delta_unit_step_inr)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* TAB 3: STRATEGY COMPARISON */}
          {tab === "strategies" && (
            <div className="space-y-5">
              {compareOpt && (
                <div className="rounded-lg border border-[#DDD9CE] bg-white p-4">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-[#101C2B]">
                    Feasible Strategy Comparison — Base CM vs. Worst-Case Shock vs. Max Regret
                  </h3>
                  <p className="text-[11px] text-[#687789]">Local SLSQP optimization (not guaranteed globally optimal); deterministic shocks (not probabilities).</p>
                  <div className="mt-2 h-64"><EChart option={compareOpt} height={256} /></div>
                </div>
              )}

              <div className="rounded-lg border border-[#DDD9CE] bg-white overflow-x-auto">
                <div className="border-b border-[#EAE6DD] px-4 py-3 text-xs font-semibold text-[#101C2B]">
                  MCDA Ranked Alternatives (Click row to inspect criterion breakdown)
                </div>
                <table className="w-full text-xs">
                  <thead className="bg-[#F4F3EF] text-[10px] uppercase tracking-wider text-[#687789]">
                    <tr>
                      <th className="px-3 py-2 text-left">Rank</th>
                      <th className="px-3 py-2 text-left">Strategy</th>
                      <th className="px-3 py-2 text-right">Score</th>
                      <th className="px-3 py-2 text-right">Base CM</th>
                      <th className="px-3 py-2 text-right">Worst-Case</th>
                      <th className="px-3 py-2 text-center">Stress</th>
                      <th className="px-3 py-2 text-right">Max Regret</th>
                      <th className="px-3 py-2 text-right">Interv. %</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EAE6DD] tabular-nums">
                    {data.decision_matrix.map((r) => (
                      <tr
                        key={r.strategy_id}
                        onClick={() => setSelectedStrategy(r)}
                        className={cn(
                          "cursor-pointer hover:bg-[#F4F3EF]/80",
                          selectedStrategy?.strategy_id === r.strategy_id && "bg-[#C7AD80]/15"
                        )}
                      >
                        <td className="px-3 py-2 font-semibold">#{r.rank}</td>
                        <td className="px-3 py-2 font-medium text-[#101C2B]">{r.label}</td>
                        <td className="px-3 py-2 text-right font-semibold">{r.composite_score?.toFixed(1)}</td>
                        <td className="px-3 py-2 text-right">{formatInr(r.base_cm_after ?? 0)}</td>
                        <td className="px-3 py-2 text-right text-[#B34040]">{formatInr(r.worst_case_cm_inr ?? 0)}</td>
                        <td className="px-3 py-2 text-center">{r.stress_viable_count}/{r.stress_total}</td>
                        <td className="px-3 py-2 text-right">{formatInr(r.max_regret_inr ?? 0)}</td>
                        <td className="px-3 py-2 text-right">{r.intervention_pct_rms?.toFixed(2)}%</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              {selectedStrategy && Object.keys(selectedStrategy.criterion_breakdown).length > 0 && (
                <div className="rounded-lg border border-[#DDD9CE] bg-white p-4">
                  <div className="text-xs font-semibold text-[#101C2B]">
                    Score Breakdown — {selectedStrategy.label} ({selectedStrategy.composite_score?.toFixed(1)} / 100)
                  </div>
                  <div className="mt-3 grid grid-cols-1 gap-2 sm:grid-cols-2 lg:grid-cols-3 text-xs">
                    {Object.entries(selectedStrategy.criterion_breakdown).map(([k, b]) => (
                      <div key={k} className="rounded border border-[#EAE6DD] bg-[#FBFBF9] p-2.5">
                        <div className="text-[11px] font-medium text-[#101C2B]">{b.label}</div>
                        <div className="mt-1 flex justify-between text-[11px] text-[#687789] tabular-nums">
                          <span>Weight: {(b.weight * 100).toFixed(1)}%</span>
                          <span>Norm: {b.normalized_score?.toFixed(2) ?? "N/A"}</span>
                          <span className="font-semibold text-[#101C2B]">+{(b.weighted_contribution * 100).toFixed(1)}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {data.excluded_alternatives.length > 0 && (
                <div className="rounded-lg border border-[#B34040]/30 bg-[#B34040]/5 p-4 space-y-2">
                  <div className="text-xs font-semibold uppercase tracking-wider text-[#7E2424]">
                    Excluded Alternatives (Hard Constraint Violations — Not Ranked)
                  </div>
                  {data.excluded_alternatives.map((ex) => (
                    <div key={ex.strategy_id} className="text-xs text-[#4C1D1D]">
                      <strong>{ex.label}:</strong> {ex.violations.join(" ")}
                    </div>
                  ))}
                </div>
              )}

              {data.ranking_sensitivity && (
                <div className="rounded-lg border border-[#DDD9CE] bg-white p-4">
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="text-xs font-semibold text-[#101C2B]">
                      OAT Weight Sensitivity Stability
                    </div>
                    <Badge tone={data.ranking_sensitivity.is_rank_robust ? "positive" : "warning"}>
                      {data.ranking_sensitivity.stability_pct?.toFixed(1) ?? "—"}% Stable ({data.ranking_sensitivity.reversals_detected} reversals / {data.ranking_sensitivity.perturbations_tested} tests)
                    </Badge>
                  </div>
                  {data.ranking_sensitivity.reversal_events.length > 0 && (
                    <div className="mt-2 space-y-1 text-xs text-[#334155]">
                      {data.ranking_sensitivity.reversal_events.map((ev, i) => (
                        <div key={i}>
                          • Shifting <strong>{ev.criterion_label}</strong> to <strong>{ev.tested_weight_pct}%</strong> flips winner to <strong>{ev.winner_label}</strong> (score {ev.winner_score.toFixed(1)}).
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          )}

          {/* TAB 4: RISK & COUNTERFACTUALS */}
          {tab === "risk" && (
            <div className="space-y-5">
              <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
                <div className="rounded-lg border border-[#DDD9CE] bg-white p-4">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-[#101C2B]">Single-Lever Break-Even Counterfactuals</h3>
                  <table className="mt-2 w-full text-xs">
                    <thead className="bg-[#F4F3EF] text-[10px] uppercase text-[#687789]">
                      <tr>
                        <th className="px-2 py-1.5 text-left">Lever</th>
                        <th className="px-2 py-1.5 text-right">Baseline</th>
                        <th className="px-2 py-1.5 text-right">Required</th>
                        <th className="px-2 py-1.5 text-right">Δ%</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#EAE6DD] tabular-nums">
                      {data.counterfactuals.single_lever_break_even.map((c) => (
                        <tr key={c.lever}>
                          <td className="px-2 py-1.5 font-medium">{c.label}</td>
                          <td className="px-2 py-1.5 text-right">{c.baseline_value.toFixed(2)}</td>
                          <td className="px-2 py-1.5 text-right font-semibold">{c.required_value?.toFixed(2) ?? "N/A"}</td>
                          <td className="px-2 py-1.5 text-right">{c.pct_change !== null ? `${c.pct_change > 0 ? "+" : ""}${c.pct_change.toFixed(1)}%` : "—"}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                  <div className="mt-3 rounded border border-[#EAE6DD] bg-[#FBFBF9] p-2.5 text-[11px] text-[#334155]">
                    <strong>Locked-Volume Break-Even ({data.counterfactuals.locked_volume_break_even.volume_locked_at_orders_per_sn.toFixed(2)} orders/sn):</strong>{" "}
                    {data.counterfactuals.locked_volume_break_even.status} ·{" "}
                    {data.counterfactuals.locked_volume_break_even.cm_after_store_inr !== null
                      ? `CM ${formatInr(data.counterfactuals.locked_volume_break_even.cm_after_store_inr)} at ${data.counterfactuals.locked_volume_break_even.intervention_pct_rms?.toFixed(2)}% RMS`
                      : data.counterfactuals.locked_volume_break_even.infeasibility_reason}
                  </div>
                </div>

                <div className="rounded-lg border border-[#DDD9CE] bg-white p-4">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-[#101C2B]">
                    Fee Restoration × Assumed Demand Retention (Illustrative Grid)
                  </h3>
                  <p className="text-[11px] text-[#687789]">{data.counterfactuals.fee_retention_grid.disclaimer}</p>
                  <div className="mt-2 overflow-x-auto">
                    <table className="w-full text-[11px] tabular-nums">
                      <thead>
                        <tr className="bg-[#F4F3EF]">
                          <th className="px-2 py-1 text-left">Fee \ Ret.</th>
                          {data.counterfactuals.fee_retention_grid.retention_pcts.map((rp) => (
                            <th key={rp} className="px-2 py-1 text-right">{rp}%</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#EAE6DD]">
                        {data.counterfactuals.fee_retention_grid.fee_levels.map((fee) => (
                          <tr key={fee}>
                            <td className="px-2 py-1.5 font-medium">₹{fee.toFixed(0)}</td>
                            {data.counterfactuals.fee_retention_grid.retention_pcts.map((rp) => {
                              const cell = data.counterfactuals.fee_retention_grid.rows.find(
                                (r) => r.delivery_fee_inr === Number(fee.toFixed(2)) && r.retention_pct === rp
                              );
                              const cm = cell?.cm_after_store_inr ?? 0;
                              return (
                                <td
                                  key={rp}
                                  className={cn(
                                    "px-2 py-1.5 text-right font-medium",
                                    cm >= 0 ? "bg-[#216B53]/15 text-[#14533E]" : "bg-[#B34040]/10 text-[#7E2424]"
                                  )}
                                >
                                  {formatInrCompact(cm)}
                                </td>
                              );
                            })}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>

              <div className="rounded-lg border border-[#DDD9CE] bg-white overflow-x-auto">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#EAE6DD] px-4 py-3">
                  <span className="text-xs font-semibold text-[#101C2B]">
                    Structured Risk Register ({data.risk_summary.register.length} items) · Minimax Regret: {data.risk_summary.minimax_regret_strategy_label}
                  </span>
                  <div className="flex gap-1">
                    {["ALL", "CRITICAL", "HIGH", "MEDIUM", "LOW"].map((sev) => (
                      <button
                        key={sev}
                        type="button"
                        onClick={() => setRiskFilter(sev)}
                        className={cn(
                          "rounded px-2 py-0.5 text-[10px] font-medium",
                          riskFilter === sev ? "bg-[#101C2B] text-white" : "bg-[#F4F3EF] text-[#687789]"
                        )}
                      >
                        {sev}
                      </button>
                    ))}
                  </div>
                </div>
                <table className="w-full text-xs">
                  <thead className="bg-[#F4F3EF] text-[10px] uppercase text-[#687789]">
                    <tr>
                      <th className="px-3 py-2 text-left">ID</th>
                      <th className="px-3 py-2 text-left">Severity</th>
                      <th className="px-3 py-2 text-left">Risk</th>
                      <th className="px-3 py-2 text-left">Owner</th>
                      <th className="px-3 py-2 text-left">Reversal Trigger</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EAE6DD]">
                    {data.risk_summary.register
                      .filter((r) => riskFilter === "ALL" || r.severity === riskFilter)
                      .map((r) => (
                        <tr key={r.risk_id}>
                          <td className="px-3 py-2 font-mono text-[11px]">{r.risk_id}</td>
                          <td className="px-3 py-2">
                            <Badge tone={r.severity === "CRITICAL" ? "negative" : r.severity === "HIGH" ? "warning" : "neutral"}>
                              {r.severity}
                            </Badge>
                          </td>
                          <td className="px-3 py-2">
                            <div className="font-medium text-[#101C2B]">{r.title}</div>
                            <div className="text-[11px] text-[#687789]">{r.mitigation}</div>
                          </td>
                          <td className="px-3 py-2 text-[11px] text-[#475569]">{r.owner_role}</td>
                          <td className="px-3 py-2 text-[11px] text-[#475569]">{r.reversal_trigger}</td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* TAB 5: MARKET & STORE ACTIONS */}
          {tab === "markets" && (
            <div className="space-y-5">
              <div className="rounded-lg border border-[#C7AD80]/50 bg-[#F4F3EF] px-4 py-3 text-xs text-[#1E293B]">
                <strong>Regional Loss Distinction:</strong> Worst total contribution loss is{" "}
                <strong>{data.market_actions.worst_city_by_total_loss}</strong>; worst per-order deficit is{" "}
                <strong>{data.market_actions.worst_city_by_cm_per_order}</strong>. Only{" "}
                <strong>{data.market_actions.profitable_stores_count}/{data.market_actions.total_stores_count}</strong>{" "}
                stores are currently contribution-positive. {data.market_actions.governance_note}
              </div>

              <div className="rounded-lg border border-[#DDD9CE] bg-white p-4 flex flex-wrap items-center gap-6 text-xs">
                <label className="space-y-1">
                  <span className="text-[#475569]">Avoidable Fixed Cost Assumption: <strong className="tabular-nums">{avoidablePct}%</strong></span>
                  <input type="range" min={0} max={100} step={5} value={avoidablePct} onChange={(e) => setAvoidablePct(Number(e.target.value))} className="block w-48 accent-[#101C2B]" />
                </label>
                <label className="space-y-1">
                  <span className="text-[#475569]">Same-City Demand Transfer: <strong className="tabular-nums">{transferPct}%</strong></span>
                  <input type="range" min={0} max={60} step={5} value={transferPct} onChange={(e) => setTransferPct(Number(e.target.value))} className="block w-48 accent-[#101C2B]" />
                </label>
              </div>

              <div className="rounded-lg border border-[#DDD9CE] bg-white overflow-x-auto">
                <div className="border-b border-[#EAE6DD] px-4 py-3 text-xs font-semibold text-[#101C2B]">City Action Register (4 Markets)</div>
                <table className="w-full text-xs tabular-nums">
                  <thead className="bg-[#F4F3EF] text-[10px] uppercase text-[#687789]">
                    <tr>
                      <th className="px-3 py-2 text-left">City</th>
                      <th className="px-3 py-2 text-right">Orders</th>
                      <th className="px-3 py-2 text-right">Density</th>
                      <th className="px-3 py-2 text-right">BE Cont.</th>
                      <th className="px-3 py-2 text-right">CM After Fixed</th>
                      <th className="px-3 py-2 text-right">CM / Order</th>
                      <th className="px-3 py-2 text-left">Recommended Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EAE6DD]">
                    {data.market_actions.city_actions.map((c) => (
                      <tr key={c.city}>
                        <td className="px-3 py-2 font-medium">{c.city}</td>
                        <td className="px-3 py-2 text-right">{c.orders.toLocaleString()}</td>
                        <td className="px-3 py-2 text-right">{c.density_per_sn.toFixed(2)}</td>
                        <td className="px-3 py-2 text-right">{c.be_orders_continuous?.toFixed(2) ?? "—"}</td>
                        <td className={cn("px-3 py-2 text-right font-medium", c.cm_after_inr >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>{formatInr(c.cm_after_inr)}</td>
                        <td className="px-3 py-2 text-right">{formatInr(c.cm_per_order_inr ?? 0)}</td>
                        <td className="px-3 py-2"><Badge tone="neutral">{c.recommended_action}</Badge></td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="rounded-lg border border-[#DDD9CE] bg-white overflow-x-auto">
                <div className="border-b border-[#EAE6DD] px-4 py-3 text-xs font-semibold text-[#101C2B]">Portfolio Presets Comparison</div>
                <table className="w-full text-xs tabular-nums">
                  <thead className="bg-[#F4F3EF] text-[10px] uppercase text-[#687789]">
                    <tr>
                      <th className="px-3 py-2 text-left">Configuration</th>
                      <th className="px-3 py-2 text-right">Stores</th>
                      <th className="px-3 py-2 text-right">Cities</th>
                      <th className="px-3 py-2 text-right">Order Cov.</th>
                      <th className="px-3 py-2 text-right">Portfolio CM</th>
                      <th className="px-3 py-2 text-right">Δ vs. All 16</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EAE6DD]">
                    {data.market_actions.portfolio_presets.map((p) => (
                      <tr key={p.config_name}>
                        <td className="px-3 py-2 font-medium">{p.config_name}</td>
                        <td className="px-3 py-2 text-right">{p.active_stores_count}</td>
                        <td className="px-3 py-2 text-right">{p.cities_covered}/4</td>
                        <td className="px-3 py-2 text-right">{formatPct(p.order_coverage_pct)}</td>
                        <td className={cn("px-3 py-2 text-right font-medium", p.portfolio_cm_after_inr >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>{formatInr(p.portfolio_cm_after_inr)}</td>
                        <td className="px-3 py-2 text-right">{formatInr(p.delta_cm_vs_all16_inr)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* TAB 6: EXECUTION ROADMAP */}
          {tab === "roadmap" && (
            <div className="space-y-5">
              <div className="rounded-lg border border-[#DDD9CE] bg-white overflow-x-auto">
                <div className="border-b border-[#EAE6DD] px-4 py-3 text-xs font-semibold text-[#101C2B]">
                  Proposed 90-Day Execution Roadmap (Human Management Approval Required)
                </div>
                <table className="w-full text-xs">
                  <thead className="bg-[#F4F3EF] text-[10px] uppercase text-[#687789]">
                    <tr>
                      <th className="px-3 py-2 text-left">ID / Window</th>
                      <th className="px-3 py-2 text-left">Action</th>
                      <th className="px-3 py-2 text-left">Owner</th>
                      <th className="px-3 py-2 text-left">Measurable Exit Gate</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EAE6DD]">
                    {data.action_plan.map((a) => (
                      <tr key={a.action_id}>
                        <td className="px-3 py-2 whitespace-nowrap">
                          <div className="font-mono text-[11px] font-semibold">{a.action_id}</div>
                          <div className="text-[11px] text-[#687789]">{a.phase_window}</div>
                        </td>
                        <td className="px-3 py-2">
                          <div className="font-medium text-[#101C2B]">{a.title}</div>
                          <div className="text-[11px] text-[#475569] mt-0.5">{a.description}</div>
                        </td>
                        <td className="px-3 py-2 text-[11px] text-[#475569]">{a.owner_role}</td>
                        <td className="px-3 py-2 text-[11px] text-[#334155]">{a.measurable_exit_gate}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>

              <div className="rounded-lg border border-[#DDD9CE] bg-white overflow-x-auto">
                <div className="border-b border-[#EAE6DD] px-4 py-3 text-xs font-semibold text-[#101C2B]">
                  Monitoring Scorecard (Static Snapshot Cutoff: {data.data_cutoff} — No Live Feed Connected)
                </div>
                <table className="w-full text-xs">
                  <thead className="bg-[#F4F3EF] text-[10px] uppercase text-[#687789]">
                    <tr>
                      <th className="px-3 py-2 text-left">KPI</th>
                      <th className="px-3 py-2 text-left">Baseline</th>
                      <th className="px-3 py-2 text-left">Green</th>
                      <th className="px-3 py-2 text-left">Red</th>
                      <th className="px-3 py-2 text-left">Decision Trigger</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#EAE6DD]">
                    {data.monitoring_scorecard.map((m) => (
                      <tr key={m.metric_id}>
                        <td className="px-3 py-2 font-medium text-[#101C2B]">{m.metric_name}</td>
                        <td className="px-3 py-2 text-[11px] tabular-nums">{m.current_baseline}</td>
                        <td className="px-3 py-2 text-[11px] text-[#216B53]">{m.green_threshold}</td>
                        <td className="px-3 py-2 text-[11px] text-[#B34040]">{m.red_threshold}</td>
                        <td className="px-3 py-2 text-[11px] text-[#475569]">{m.decision_trigger}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Disclosures Footer */}
          <div className="rounded-lg border border-[#EAE6DD] bg-[#FBFBF9] px-4 py-3 text-[11px] text-[#687789]">
            <strong className="text-[#334155]">Governance &amp; Methodological Disclosures:</strong>{" "}
            {data.disclosures.join(" · ")}
          </div>
        </div>
      ) : null}

      {/* Evidence Inspector Drawer */}
      {showEvidence && data && (
        <div className="fixed inset-y-0 right-0 z-50 w-full max-w-md overflow-y-auto border-l border-[#DDD9CE] bg-white p-5 shadow-2xl">
          <div className="flex items-center justify-between border-b border-[#EAE6DD] pb-3">
            <h3 className="text-sm font-semibold text-[#101C2B]">Decision Evidence &amp; Saved Snapshots</h3>
            <button type="button" onClick={() => setShowEvidence(false)} className="text-xs text-[#687789] hover:text-[#101C2B]">Close</button>
          </div>
          <div className="mt-4 space-y-3">
            {data.evidence_items.map((ev) => (
              <div key={ev.evidence_id} className="rounded border border-[#EAE6DD] bg-[#FBFBF9] p-3 text-xs">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[10px] font-semibold text-[#101C2B]">{ev.evidence_id}</span>
                  <Badge tone="neutral">{ev.classification}</Badge>
                </div>
                <div className="mt-1 font-medium text-[#101C2B]">{ev.label}</div>
                <div className="mt-0.5 text-sm font-semibold tabular-nums text-[#173B49]">{ev.value_display}</div>
                <div className="mt-1 text-[11px] text-[#687789]">{ev.source} · {ev.period}</div>
                {ev.note && <div className="mt-1 text-[11px] text-[#475569]">{ev.note}</div>}
              </div>
            ))}
            {snapshots.length > 0 && (
              <div className="border-t border-[#EAE6DD] pt-3">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#687789]">Saved Local Snapshots</div>
                <div className="mt-2 space-y-1.5">
                  {snapshots.map((s) => (
                    <button
                      key={s.id}
                      type="button"
                      onClick={() => {
                        setData(s.response);
                        setShowEvidence(false);
                      }}
                      className="block w-full rounded border border-[#EAE6DD] p-2 text-left text-[11px] hover:bg-[#F4F3EF]"
                    >
                      <div className="font-medium text-[#101C2B]">{s.label}</div>
                      <div className="text-[#687789]">{s.savedAt}</div>
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
export default DecisionIntelligencePage;
