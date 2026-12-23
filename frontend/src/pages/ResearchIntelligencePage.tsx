import { useEffect, useMemo, useRef, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import type { EChartsCoreOption } from "echarts";
import {
  AlertTriangle,
  Bookmark,
  CheckCircle2,
  Copy,
  Download,
  FileText,
  History,
  PanelRightClose,
  PanelRightOpen,
  Printer,
  Search,
  ShieldAlert,
  ShieldCheck,
  Trash2,
  XCircle,
} from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import { cn, formatInrCompact } from "../services/format";
import { Badge, ErrorState, SectionHeader, Sheet } from "../components/ui";
import { EChart } from "../components/EChart";
import type {
  EvidenceClassification,
  RefundScenario,
  ResearchChartSpec,
  ResearchResponse,
} from "../types/api";

const HISTORY_KEY = "nightowl_research_saved_v1";

interface SavedResearchItem {
  id: string;
  title: string;
  savedAt: string;
  isSnapshot: boolean;
  response: ResearchResponse;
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

function renderBoldInline(text: string): string {
  return text.replace(/\*\*(.+?)\*\*/g, "$1").replace(/`/g, "");
}

function ClassBadge({ cls }: { cls: EvidenceClassification }) {
  const map: Record<EvidenceClassification, { tone: "positive" | "warning" | "neutral" | "brand" | "champagne" | "negative"; label: string }> = {
    VERIFIED_HISTORICAL: { tone: "positive", label: "Verified Historical" },
    OBSERVED_EXPERIMENT: { tone: "brand", label: "Observed Experiment" },
    FORECAST_ESTIMATE: { tone: "champagne", label: "Forecast Estimate" },
    CONDITIONAL_SCENARIO: { tone: "warning", label: "Conditional Scenario" },
    LOCAL_OPTIMIZATION: { tone: "warning", label: "Local Optimization" },
    INSUFFICIENT_EVIDENCE: { tone: "negative", label: "Insufficient Evidence" },
  };
  const m = map[cls] ?? { tone: "neutral", label: cls };
  return <Badge tone={m.tone}>{m.label}</Badge>;
}

function buildChartOption(spec: ResearchChartSpec): EChartsCoreOption {
  const isInr = spec.unit.toUpperCase().includes("INR");
  const fmtVal = (v: number) => (isInr ? formatInrCompact(v) : `${v}`);

  if (spec.chart_type === "bar_h") {
    const s0 = spec.series[0] ?? {};
    const vals = (s0.data as number[]) ?? [];
    const colorBySign = Boolean(s0.color_by_sign);
    return {
      animation: false,
      grid: { left: 165, right: 32, top: 24, bottom: 38 },
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        backgroundColor: "#101C2C",
        borderColor: "#C7AD80",
        textStyle: { color: "#F5F6F8", fontSize: 11.5 },
        valueFormatter: (v: unknown) => `${fmtVal(Number(v))}${isInr ? "" : ` ${spec.unit}`}`,
      },
      xAxis: {
        type: "value",
        name: spec.x_label,
        nameLocation: "middle",
        nameGap: 24,
        nameTextStyle: { color: "#64748B", fontSize: 10.5 },
        axisLabel: { color: "#64748B", fontSize: 10.5, formatter: fmtVal },
        splitLine: { lineStyle: { color: "#ECE9E1" } },
      },
      yAxis: {
        type: "category",
        data: spec.categories,
        axisLine: { lineStyle: { color: "#DDD9CE" } },
        axisLabel: { color: "#101C2C", fontSize: 11 },
      },
      series: [
        {
          type: "bar",
          barMaxWidth: 22,
          data: vals.map((v) => ({
            value: v,
            itemStyle: { color: colorBySign ? (v < 0 ? "#B45353" : "#287D78") : "#173B49" },
          })),
        },
      ],
    };
  }

  if (spec.chart_type === "waterfall") {
    const steps = ((spec.series[0]?.steps as { label: string; value: number; type: string }[]) ?? []);
    let running = 0;
    const base: number[] = [];
    const bar: { value: number; itemStyle: { color: string } }[] = [];
    for (const st of steps) {
      if (st.type === "start" || st.type === "subtotal" || st.type === "total") {
        const v = st.value;
        base.push(0);
        bar.push({
          value: v,
          itemStyle: { color: st.type === "total" ? (v < 0 ? "#B45353" : "#287D78") : "#101C2C" },
        });
        running = v;
      } else {
        const next = running + st.value;
        base.push(Math.min(running, next));
        bar.push({
          value: Math.abs(st.value),
          itemStyle: { color: st.value >= 0 ? "#287D78" : "#B45353" },
        });
        running = next;
      }
    }
    return {
      animation: false,
      grid: { left: 68, right: 24, top: 24, bottom: 52 },
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        backgroundColor: "#101C2C",
        textStyle: { color: "#F5F6F8", fontSize: 11.5 },
        formatter: (params: unknown) => {
          const idx = ((params as { dataIndex: number }[])?.[0]?.dataIndex) ?? 0;
          const st = steps[idx];
          return st ? `<b>${st.label}</b><br/>${formatInrCompact(st.value)}` : "";
        },
      },
      xAxis: {
        type: "category",
        data: steps.map((s) => s.label),
        axisLabel: { color: "#101C2C", fontSize: 10.5, interval: 0, rotate: steps.length > 5 ? 16 : 0 },
        axisLine: { lineStyle: { color: "#DDD9CE" } },
      },
      yAxis: {
        type: "value",
        axisLabel: { color: "#64748B", fontSize: 10.5, formatter: (v: number) => formatInrCompact(v) },
        splitLine: { lineStyle: { color: "#ECE9E1" } },
      },
      series: [
        { type: "bar", stack: "wf", silent: true, itemStyle: { color: "transparent" }, data: base },
        { type: "bar", stack: "wf", barMaxWidth: 42, data: bar },
      ],
    };
  }

  if (spec.chart_type === "line") {
    return {
      animation: false,
      grid: { left: 56, right: 24, top: 36, bottom: 42 },
      legend: { top: 4, left: 0, textStyle: { color: "#101C2C", fontSize: 11 } },
      tooltip: {
        trigger: "axis",
        backgroundColor: "#101C2C",
        textStyle: { color: "#F5F6F8", fontSize: 11.5 },
      },
      xAxis: {
        type: "category",
        data: spec.categories,
        axisLabel: { color: "#64748B", fontSize: 10 },
      },
      yAxis: {
        type: "value",
        axisLabel: { color: "#64748B", fontSize: 10.5 },
        splitLine: { lineStyle: { color: "#ECE9E1" } },
      },
      series: spec.series.map((s) => ({
        name: String(s.name ?? ""),
        type: "line",
        symbol: "none",
        lineStyle: { color: String(s.color ?? "#173B49"), width: 2, type: s.dashed ? "dashed" : "solid" },
        data: s.data as (number | null)[],
        markLine:
          spec.reference_lines.length > 0
            ? {
                silent: true,
                symbol: "none",
                data: spec.reference_lines.map((rl) => ({
                  yAxis: rl.y,
                  lineStyle: { color: "#B45353", type: "dashed" },
                  label: { formatter: rl.label ?? "", color: "#8F2E2E", fontSize: 10 },
                })),
              }
            : undefined,
      })),
    };
  }

  // Default vertical bar
  const s0 = spec.series[0] ?? {};
  const vals = (s0.data as number[]) ?? [];
  const colorBySign = Boolean(s0.color_by_sign);
  return {
    animation: false,
    grid: { left: 64, right: 24, top: 24, bottom: 48 },
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "shadow" },
      backgroundColor: "#101C2C",
      textStyle: { color: "#F5F6F8", fontSize: 11.5 },
      valueFormatter: (v: unknown) => `${fmtVal(Number(v))}${isInr ? "" : ` ${spec.unit}`}`,
    },
    xAxis: {
      type: "category",
      data: spec.categories,
      axisLabel: { color: "#101C2C", fontSize: 10.5, interval: 0, rotate: spec.categories.length > 6 ? 18 : 0 },
    },
    yAxis: {
      type: "value",
      axisLabel: { color: "#64748B", fontSize: 10.5, formatter: fmtVal },
      splitLine: { lineStyle: { color: "#ECE9E1" } },
    },
    series: [
      {
        type: "bar",
        barMaxWidth: 36,
        data: vals.map((v) => ({
          value: v,
          itemStyle: { color: colorBySign ? (v < 0 ? "#B45353" : "#287D78") : "#173B49" },
        })),
      },
    ],
  };
}

function downloadChartCsv(spec: ResearchChartSpec) {
  if (!spec.table_data.length) return;
  const cols = Object.keys(spec.table_data[0]);
  const lines = [
    cols.join(","),
    ...spec.table_data.map((r) => cols.map((c) => JSON.stringify(r[c] ?? "")).join(",")),
  ];
  downloadBlob(lines.join("\n"), `${spec.chart_id}.csv`, "text/csv;charset=utf-8");
}

export function ResearchIntelligencePage() {
  const { showToast } = useApp();
  const [searchParams] = useSearchParams();
  const [question, setQuestion] = useState("");
  const [city, setCity] = useState("");
  const [scenario, setScenario] = useState<RefundScenario>("A");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [active, setActive] = useState<ResearchResponse | null>(null);
  const [showEvidence, setShowEvidence] = useState(true);
  const [showHistory, setShowHistory] = useState(false);
  const abortRef = useRef<AbortController | null>(null);
  const requestSeqRef = useRef(0);

  const [saved, setSaved] = useState<SavedResearchItem[]>(() => {
    try {
      const raw = localStorage.getItem(HISTORY_KEY);
      return raw ? (JSON.parse(raw) as SavedResearchItem[]) : [];
    } catch {
      return [];
    }
  });

  const capQ = useQuery({
    queryKey: ["research-capabilities"],
    queryFn: api.researchCapabilities,
    staleTime: 10 * 60 * 1000,
  });

  const starterQ = useQuery({
    queryKey: ["research-starters"],
    queryFn: api.researchStarterQuestions,
    staleTime: 60 * 60 * 1000,
  });

  const persistSaved = (next: SavedResearchItem[]) => {
    setSaved(next);
    try {
      localStorage.setItem(HISTORY_KEY, JSON.stringify(next));
    } catch {
      // ignore quota error
    }
  };

  const runQuery = async (text?: string, inheritContext = false) => {
    const q = (text ?? question).trim();
    if (!q) return;
    setQuestion(q);
    abortRef.current?.abort();
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    const seq = ++requestSeqRef.current;
    setLoading(true);
    setError(null);
    try {
      const res = await api.researchQuery(
        {
          question: q,
          city: city || null,
          refund_scenario: scenario,
          context:
            inheritContext && active
              ? [
                  {
                    question: active.question,
                    intent: active.intent,
                    scope: active.scope,
                    evidence_ids: active.evidence.map((e) => e.evidence_id),
                  },
                ]
              : [],
        },
        ctrl.signal
      );
      if (seq === requestSeqRef.current) {
        setActive(res);
      }
    } catch (err) {
      if ((err as Error).name !== "AbortError" && seq === requestSeqRef.current) {
        setError((err as Error).message);
      }
    } finally {
      if (seq === requestSeqRef.current) {
        setLoading(false);
      }
    }
  };

  const handleCancel = () => {
    abortRef.current?.abort();
    setLoading(false);
    showToast("Research request cancelled", "info");
  };

  const handleSave = () => {
    if (!active) return;
    const item: SavedResearchItem = {
      id: `sv_${Date.now()}`,
      title: active.question.slice(0, 68),
      savedAt: new Date().toLocaleString("en-IN", { day: "2-digit", month: "short", hour: "2-digit", minute: "2-digit" }),
      isSnapshot: true,
      response: active,
    };
    persistSaved([item, ...saved].slice(0, 20));
    showToast("Saved research brief locally");
  };

  const handleRename = (id: string, curTitle: string) => {
    const next = window.prompt("Rename saved research brief:", curTitle);
    if (!next?.trim()) return;
    persistSaved(saved.map((s) => (s.id === id ? { ...s, title: next.trim() } : s)));
  };

  const handleDuplicate = (item: SavedResearchItem) => {
    const copy: SavedResearchItem = { ...item, id: `sv_${Date.now()}`, title: `${item.title} (Copy)` };
    persistSaved([copy, ...saved].slice(0, 20));
  };

  const handleExport = async (fmt: "markdown" | "csv" | "json") => {
    if (!active) return;
    try {
      const content = await api.researchExport(fmt, active);
      const ext = fmt === "markdown" ? "md" : fmt;
      const mime = fmt === "markdown" ? "text/markdown" : fmt === "csv" ? "text/csv" : "application/json";
      downloadBlob(content, `${active.request_id}_research_brief.${ext}`, mime);
      showToast(`Exported ${fmt.toUpperCase()} brief`);
    } catch (err) {
      showToast((err as Error).message, "warning");
    }
  };

  const groupedStarters = useMemo(() => {
    const map = new Map<string, string[]>();
    for (const q of starterQ.data?.questions ?? []) {
      const list = map.get(q.category) ?? [];
      list.push(q.question);
      map.set(q.category, list);
    }
    return Array.from(map.entries());
  }, [starterQ.data]);

  const provMode = active?.provider_mode ?? capQ.data?.provider.provider_mode ?? "Local analytical mode";

  useEffect(() => {
    const qParam = searchParams.get("q");
    if (qParam && !active && !loading) {
      void runQuery(qParam);
    }
  }, [searchParams]);

  return (
    <div className="space-y-5">
      {/* ── TOP: RESEARCH COMMAND BAR ──────────────────────────────────────── */}
      <section className="bg-[#101C2C] text-white border border-[#101C2C] border-t-2 border-t-[#C7AD80] p-5">
        <div className="flex flex-wrap items-center justify-between gap-3 mb-3">
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <span className="eyebrow text-[#C7AD80]">Phase 8C · Research Intelligence</span>
              <Badge tone={provMode === "AI-assisted research" ? "positive" : "champagne"}>{provMode}</Badge>
            </div>
            <h2 className="text-[18px] sm:text-[20px] font-semibold tracking-tight text-white mt-1">
              Evidence-Grounded Financial Research Terminal
            </h2>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setShowHistory((v) => !v)}
              className="inline-flex items-center gap-1.5 border border-white/20 bg-white/[0.06] px-2.5 py-1.5 text-[11.5px] text-[#CBD5E1] hover:text-white"
            >
              <History className="h-3.5 w-3.5" /> Saved ({saved.length})
            </button>
            <button
              type="button"
              onClick={() => setShowEvidence((v) => !v)}
              className="inline-flex items-center gap-1.5 border border-white/20 bg-white/[0.06] px-2.5 py-1.5 text-[11.5px] text-[#CBD5E1] hover:text-white"
            >
              {showEvidence ? <PanelRightClose className="h-3.5 w-3.5" /> : <PanelRightOpen className="h-3.5 w-3.5" />}
              Evidence
            </button>
          </div>
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            void runQuery();
          }}
          className="flex flex-col md:flex-row gap-2.5"
        >
          <div className="flex-1 flex items-center gap-2 border border-white/20 bg-[#17273B] px-3 py-2">
            <Search className="h-4 w-4 text-[#C7AD80] shrink-0" />
            <input
              aria-label="Research question"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="Ask about unit economics, Q1–Q12, A/B experiment, forecasts, optimizer, or store portfolios..."
              className="w-full bg-transparent text-[13px] text-white placeholder:text-[#9EB0C4] focus:outline-none"
            />
          </div>

          <select
            aria-label="Market scope"
            value={city}
            onChange={(e) => setCity(e.target.value)}
            className="border border-white/20 bg-[#17273B] px-2.5 py-2 text-[12px] text-white"
          >
            <option value="">All 4 Markets</option>
            <option value="Bengaluru">Bengaluru</option>
            <option value="Mumbai">Mumbai</option>
            <option value="Gurugram">Gurugram</option>
            <option value="Hyderabad">Hyderabad</option>
          </select>

          <select
            aria-label="Refund scenario"
            value={scenario}
            onChange={(e) => setScenario(e.target.value as RefundScenario)}
            className="border border-white/20 bg-[#17273B] px-2.5 py-2 text-[12px] text-white"
          >
            <option value="A">Scenario A (0%)</option>
            <option value="B">Scenario B (22%)</option>
            <option value="C">Scenario C (100%)</option>
          </select>

          {loading ? (
            <button
              type="button"
              onClick={handleCancel}
              className="inline-flex items-center justify-center gap-1.5 border border-[#E7C6C6] bg-[#B45353] px-4 py-2 text-[12px] font-semibold text-white"
            >
              <XCircle className="h-3.5 w-3.5" /> Cancel
            </button>
          ) : (
            <button
              type="submit"
              className="inline-flex items-center justify-center gap-1.5 border border-[#C7AD80] bg-[#C7AD80] px-4 py-2 text-[12px] font-semibold text-[#101C2C] hover:bg-[#DFD0B4]"
            >
              Execute Research
            </button>
          )}
        </form>
      </section>

      {error && <ErrorState message={error} />}

      {/* ── SECONDARY DRAWER: SAVED RESEARCH ───────────────────────────────── */}
      {showHistory && (
        <Sheet className="p-4">
          <SectionHeader
            eyebrow="Local Browser Storage"
            title={`Saved Research Briefs (${saved.length})`}
            subtitle="Saved briefs preserve historical snapshot results and are not live recomputations."
          />
          {saved.length === 0 ? (
            <div className="text-[12px] text-[#64748B]">No saved briefs yet. Execute a query and click Save.</div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 text-[12px]">
              {saved.map((item) => (
                <div key={item.id} className="border border-[#DDD9CE] bg-[#F5F6F8]/60 p-3 space-y-2">
                  <div className="flex items-start justify-between gap-2">
                    <button
                      type="button"
                      onClick={() => {
                        setActive(item.response);
                        setQuestion(item.response.question);
                        setShowHistory(false);
                      }}
                      className="text-left font-semibold text-[#101C2C] hover:underline leading-snug"
                    >
                      {item.title}
                    </button>
                    <button
                      type="button"
                      onClick={() => persistSaved(saved.filter((s) => s.id !== item.id))}
                      aria-label={`Delete ${item.title}`}
                      className="text-[#64748B] hover:text-[#B45353]"
                    >
                      <Trash2 className="h-3.5 w-3.5" />
                    </button>
                  </div>
                  <div className="text-[10.5px] text-[#64748B] tabular-nums">
                    Snapshot · {item.savedAt} · Scen {item.response.scope.refund_scenario}
                  </div>
                  <div className="flex gap-2 text-[10.5px] text-[#173B49]">
                    <button type="button" onClick={() => handleRename(item.id, item.title)} className="hover:underline">Rename</button>
                    <button type="button" onClick={() => handleDuplicate(item)} className="hover:underline">Duplicate</button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </Sheet>
      )}

      {/* ── MAIN WORKSPACE + COLLAPSIBLE EVIDENCE INSPECTOR ────────────────── */}
      <div className={cn("grid gap-5", showEvidence && active ? "grid-cols-1 xl:grid-cols-3" : "grid-cols-1")}>
        <div className={cn("space-y-5", showEvidence && active && "xl:col-span-2")}>
          {active ? (
            <Sheet className="p-5 space-y-5">
              {/* Status Header & Actions */}
              <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#ECE9E1] pb-3.5">
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <ClassBadge cls={active.classification} />
                    <Badge tone={active.status === "COMPLETED" ? "neutral" : active.status === "BLOCKED_UNSAFE" ? "negative" : "warning"}>
                      {active.status}
                    </Badge>
                    <span className="text-[11px] font-mono text-[#64748B]">{active.request_id}</span>
                  </div>
                  <h3 className="text-[16px] font-semibold text-[#101C2C]">{active.question}</h3>
                  <div className="text-[11px] text-[#64748B] tabular-nums">
                    Scope: {active.scope.city ?? "All 4 Markets"} · Scenario {active.scope.refund_scenario} · {active.execution.total_tool_calls} tool(s) · {active.execution.total_duration_ms.toFixed(0)} ms
                  </div>
                </div>

                <div className="flex flex-wrap items-center gap-1.5">
                  <button type="button" onClick={handleSave} className="inline-flex items-center gap-1 border border-[#DDD9CE] px-2 py-1 text-[11px] font-medium hover:bg-[#F4F3EF]">
                    <Bookmark className="h-3 w-3" /> Save
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      navigator.clipboard?.writeText(renderBoldInline(`${active.direct_answer}\n\n${active.executive_assessment}`));
                      showToast("Copied executive summary");
                    }}
                    className="inline-flex items-center gap-1 border border-[#DDD9CE] px-2 py-1 text-[11px] font-medium hover:bg-[#F4F3EF]"
                  >
                    <Copy className="h-3 w-3" /> Copy
                  </button>
                  <button type="button" onClick={() => void handleExport("markdown")} className="inline-flex items-center gap-1 border border-[#DDD9CE] px-2 py-1 text-[11px] font-medium hover:bg-[#F4F3EF]">
                    <FileText className="h-3 w-3" /> MD
                  </button>
                  <button type="button" onClick={() => void handleExport("csv")} className="inline-flex items-center gap-1 border border-[#DDD9CE] px-2 py-1 text-[11px] font-medium hover:bg-[#F4F3EF]">
                    <Download className="h-3 w-3" /> CSV
                  </button>
                  <button type="button" onClick={() => window.print()} className="inline-flex items-center gap-1 border border-[#DDD9CE] px-2 py-1 text-[11px] font-medium hover:bg-[#F4F3EF]">
                    <Printer className="h-3 w-3" /> PDF
                  </button>
                </div>
              </div>

              {/* Direct Answer */}
              <div
                className={cn(
                  "border-l-4 px-4 py-3 text-[13.5px] leading-relaxed",
                  active.status === "BLOCKED_UNSAFE"
                    ? "border-l-[#B45353] bg-[#F9EDED] text-[#8F2E2E]"
                    : active.status === "UNSUPPORTED"
                    ? "border-l-[#825D1F] bg-[#F8F2E6] text-[#73521A]"
                    : "border-l-[#173B49] bg-[#F5F6F8] text-[#101C2C]"
                )}
              >
                <div className="eyebrow text-[10px] opacity-75 mb-1 flex items-center gap-1">
                  {active.status === "BLOCKED_UNSAFE" ? <ShieldAlert className="h-3.5 w-3.5" /> : <CheckCircle2 className="h-3.5 w-3.5" />}
                  Direct Answer
                </div>
                <div className="font-medium">{renderBoldInline(active.direct_answer)}</div>
              </div>

              {/* Executive Assessment */}
              <div className="text-[12.5px] text-[#26384A] leading-relaxed">
                <div className="eyebrow text-[#64748B] mb-1">Executive Assessment</div>
                <p>{renderBoldInline(active.executive_assessment)}</p>
              </div>

              {/* Verified Quantitative Findings */}
              {active.key_findings.length > 0 && (
                <div>
                  <div className="eyebrow text-[#64748B] mb-2">Verified Quantitative Findings</div>
                  <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-2.5 tabular-nums">
                    {active.key_findings.map((f) => (
                      <div key={f.claim_id} className="border border-[#DDD9CE] border-t-2 border-t-[#101C2C] bg-white px-3 py-2.5">
                        <div className="flex items-start justify-between gap-2 text-[10.5px] text-[#64748B]">
                          <span className="truncate font-semibold uppercase tracking-[0.04em]">{f.label}</span>
                          {f.verified ? <ShieldCheck className="h-3.5 w-3.5 text-[#287D78] shrink-0" /> : <AlertTriangle className="h-3.5 w-3.5 text-[#B45353] shrink-0" />}
                        </div>
                        <div className="text-[16px] font-semibold text-[#101C2C] mt-1">{f.display_value}</div>
                        <div className="text-[10px] text-[#64748B] mt-0.5 font-mono">{f.evidence_ids.join(", ")}</div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* Dynamic Validated Charts */}
              {active.charts.map((ch) => (
                <div key={ch.chart_id} className="border border-[#DDD9CE] p-4 bg-white">
                  <div className="flex flex-wrap items-start justify-between gap-2 mb-2">
                    <div>
                      <div className="text-[13px] font-semibold text-[#101C2C]">{ch.title}</div>
                      <div className="text-[11px] text-[#64748B]">{ch.subtitle} · {ch.scenario} · {ch.period}</div>
                    </div>
                    {ch.table_data.length > 0 && (
                      <button
                        type="button"
                        onClick={() => downloadChartCsv(ch)}
                        className="inline-flex items-center gap-1 border border-[#DDD9CE] px-2 py-0.5 text-[10.5px] text-[#101C2C] hover:bg-[#F4F3EF]"
                      >
                        <Download className="h-3 w-3" /> Chart CSV
                      </button>
                    )}
                  </div>
                  <EChart option={buildChartOption(ch)} height={290} />
                </div>
              ))}

              {/* Structured Tables */}
              {active.tables.map((tbl, ti) => (
                <div key={ti} className="space-y-1.5">
                  <div className="eyebrow text-[#64748B]">{tbl.title}</div>
                  {tbl.rows.length > 0 && (
                    <div className="overflow-x-auto border border-[#DDD9CE]">
                      <table className="w-full text-[11.5px] tabular-nums">
                        <thead className="bg-[#F4F3EF] text-[#5C6B7C] uppercase text-[10px]">
                          <tr>
                            {Object.keys(tbl.rows[0]).map((col) => (
                              <th key={col} className="px-3 py-1.5 text-left font-semibold">{col}</th>
                            ))}
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#ECE9E1]">
                          {tbl.rows.map((row, ri) => (
                            <tr key={ri} className="hover:bg-[#F5F6F8]">
                              {Object.keys(tbl.rows[0]).map((col) => (
                                <td key={col} className="px-3 py-1.5 text-[#101C2C]">{String(row[col] ?? "—")}</td>
                              ))}
                            </tr>
                          ))}
                        </tbody>
                      </table>
                    </div>
                  )}
                </div>
              ))}

              {/* Implications & Limitations */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-[12px]">
                {active.business_implications.length > 0 && (
                  <div className="border border-[#DDD9CE] bg-[#F5F6F8]/60 p-3.5">
                    <div className="eyebrow text-[#173B49] mb-1.5">Business Implications</div>
                    <ul className="list-disc pl-4 space-y-1 text-[#26384A]">
                      {active.business_implications.map((b, i) => <li key={i}>{b}</li>)}
                    </ul>
                  </div>
                )}
                {active.limitations.length > 0 && (
                  <div className="border border-[#E4D2B0] bg-[#F8F2E6]/70 p-3.5">
                    <div className="eyebrow text-[#825D1F] mb-1.5">Assumptions &amp; Guardrails</div>
                    <ul className="list-disc pl-4 space-y-1 text-[#73521A]">
                      {active.limitations.map((l, i) => <li key={i}>{l}</li>)}
                    </ul>
                  </div>
                )}
              </div>

              {/* Follow-up suggestions */}
              {active.suggested_follow_ups.length > 0 && (
                <div className="pt-2 border-t border-[#ECE9E1]">
                  <div className="eyebrow text-[#64748B] mb-2">Suggested Next Research</div>
                  <div className="flex flex-wrap gap-2">
                    {active.suggested_follow_ups.map((fq) => (
                      <button
                        key={fq}
                        type="button"
                        onClick={() => void runQuery(fq, true)}
                        className="border border-[#DDD9CE] bg-white px-2.5 py-1 text-[11.5px] text-[#173B49] hover:bg-[#101C2C] hover:text-white transition-colors"
                      >
                        {fq}
                      </button>
                    ))}
                  </div>
                </div>
              )}
            </Sheet>
          ) : null}

          {/* Starter Research Questions */}
          <Sheet className="p-5">
            <SectionHeader
              eyebrow="Functional Starter Research Library"
              title="Launch an Evidence-Grounded Investigation"
              subtitle={`Every question executes real validated services across ${capQ.data?.tools.length ?? 21} approved read-only tools. Arbitrary NL2SQL is disabled.`}
            />
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
              {groupedStarters.map(([cat, qs]) => (
                <div key={cat} className="space-y-1.5">
                  <div className="eyebrow text-[#825D1F]">{cat}</div>
                  <div className="space-y-1">
                    {qs.map((q) => (
                      <button
                        key={q}
                        type="button"
                        onClick={() => void runQuery(q)}
                        className="w-full text-left border border-[#DDD9CE] bg-[#F5F6F8]/50 px-2.5 py-1.5 text-[11.5px] text-[#101C2C] hover:border-[#101C2C] hover:bg-white transition-colors"
                      >
                        {q}
                      </button>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </Sheet>
        </div>

        {/* ── RIGHT: COLLAPSIBLE EVIDENCE INSPECTOR ──────────────────────────── */}
        {showEvidence && active && (
          <aside className="space-y-4">
            <Sheet className="p-4 space-y-3">
              <div className="eyebrow text-[#825D1F]">Evidence Inspector ({active.evidence.length})</div>
              {active.evidence.length === 0 ? (
                <div className="text-[11.5px] text-[#64748B]">No evidence records generated for this response.</div>
              ) : (
                <div className="space-y-2.5 max-h-[500px] overflow-y-auto pr-1 text-[11px]">
                  {active.evidence.map((ev) => (
                    <div key={ev.evidence_id} className="border border-[#DDD9CE] bg-[#F5F6F8]/60 p-2.5 space-y-1">
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-mono font-semibold text-[#101C2C]">{ev.evidence_id}</span>
                        <Badge tone="neutral">{ev.source_type}</Badge>
                      </div>
                      <div className="font-medium text-[#173B49]">{ev.source_name}</div>
                      {ev.metric_id && (
                        <div className="tabular-nums text-[#101C2C]">
                          {ev.metric_id}: <strong>{String(ev.metric_value ?? "—")}</strong> {ev.unit ?? ""}
                        </div>
                      )}
                      <div className="text-[#64748B] break-all">Source: <code>{ev.source_location}</code></div>
                      <div className="text-[#64748B]">Tool: <code>{ev.executed_query_or_tool}</code></div>
                      <div className="text-[#64748B]">Period: {ev.observation_period}</div>
                      {ev.formula && <div className="text-[#64748B]">Formula: {ev.formula}</div>}
                      {ev.limitations && <div className="text-[#73521A] italic">{ev.limitations}</div>}
                    </div>
                  ))}
                </div>
              )}
            </Sheet>

            <Sheet className="p-4 space-y-2 text-[11px]">
              <div className="eyebrow text-[#64748B]">Execution Summary</div>
              <div className="flex justify-between">
                <span className="text-[#64748B]">Provider Mode</span>
                <span className="font-medium text-[#101C2C]">{active.execution.provider_mode}</span>
              </div>
              <div className="flex justify-between">
                <span className="text-[#64748B]">Intent</span>
                <code className="text-[#101C2C]">{active.execution.intent}</code>
              </div>
              <div className="flex justify-between">
                <span className="text-[#64748B]">SQL Policy</span>
                <span className="text-right text-[#287D78] font-medium">Read-only templates</span>
              </div>
              <div className="flex justify-between tabular-nums">
                <span className="text-[#64748B]">Latency</span>
                <span className="font-medium">{active.execution.total_duration_ms.toFixed(1)} ms</span>
              </div>
              <div className="pt-1.5 border-t border-[#ECE9E1] space-y-1">
                {active.execution.tools_called.map((tc, i) => (
                  <div key={i} className="flex items-center justify-between gap-2 font-mono text-[10.5px]">
                    <span className="truncate text-[#173B49]">{tc.tool_name}</span>
                    <span className={tc.status === "SUCCESS" ? "text-[#287D78]" : "text-[#B45353]"}>
                      {tc.duration_ms.toFixed(0)}ms
                    </span>
                  </div>
                ))}
              </div>
              {active.execution.warnings.length > 0 && (
                <div className="pt-1.5 border-t border-[#ECE9E1] text-[#825D1F] space-y-0.5">
                  {active.execution.warnings.map((w, i) => <div key={i}>⚠ {w}</div>)}
                </div>
              )}
            </Sheet>
          </aside>
        )}
      </div>
    </div>
  );
}
export default ResearchIntelligencePage;
