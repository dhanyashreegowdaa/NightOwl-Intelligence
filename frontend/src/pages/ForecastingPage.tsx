import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import type { EChartsCoreOption } from "echarts";
import {
  AlertTriangle,
  BarChart3,
  Download,
  FileText,
  Info,
  Layers,
  ShieldCheck,
  TrendingUp,
} from "lucide-react";
import { api } from "../services/api";
import {
  cn,
  formatCount,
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
  ForecastFinancialRow,
  RefundScenario,
  RiskClassification,
} from "../types/api";

type TabId = "demand" | "markets" | "models" | "financial" | "evidence";

const TABS: { id: TabId; label: string; icon: typeof TrendingUp }[] = [
  { id: "demand", label: "Demand Outlook", icon: TrendingUp },
  { id: "markets", label: "Market Outlook", icon: Layers },
  { id: "models", label: "Model Performance", icon: BarChart3 },
  { id: "financial", label: "Financial Outlook", icon: FileText },
  { id: "evidence", label: "Evidence & Limits", icon: ShieldCheck },
];

const SCENARIO_LABEL: Record<RefundScenario, string> = {
  A: "Scenario A · Official (0%)",
  B: "Scenario B · Sensitivity (22%)",
  C: "Scenario C · Stress (100%)",
};

function RiskBadge({ risk }: { risk: RiskClassification }) {
  if (risk === "ABOVE_BREAK_EVEN") {
    return <Badge tone="positive">Above BE Range</Badge>;
  }
  if (risk === "OVERLAPS_BREAK_EVEN") {
    return <Badge tone="warning">Overlaps BE Range</Badge>;
  }
  if (risk === "BELOW_BREAK_EVEN") {
    return <Badge tone="negative">Below BE Range</Badge>;
  }
  return <Badge tone="neutral">Insufficient Evidence</Badge>;
}

function formatShortDate(iso: string): string {
  const parts = iso.split("-");
  if (parts.length !== 3) return iso;
  const months = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  const m = Number(parts[1]) - 1;
  return `${parts[2]} ${months[m] ?? parts[1]}`;
}

export function ForecastingPage() {
  const [tab, setTab] = useState<TabId>("demand");
  const [horizon, setHorizon] = useState<7 | 14>(7);
  const [city, setCity] = useState<string>("");
  const [storeId, setStoreId] = useState<string>("");
  const [scenario, setScenario] = useState<RefundScenario>("A");

  // Backtesting interactive controls
  const [btModel, setBtModel] = useState<string>("");
  const [btSplit, setBtSplit] = useState<"validation" | "holdout">("holdout");
  const [btHorizon, setBtHorizon] = useState<1 | 7 | 14>(7);
  const [btCity, setBtCity] = useState<string>("");

  const overviewQ = useQuery({
    queryKey: ["forecast-overview"],
    queryFn: api.forecastOverview,
  });

  const demandQ = useQuery({
    queryKey: ["forecast-demand", horizon, city, storeId],
    queryFn: () => api.forecastDemand(horizon, city || undefined, storeId || undefined),
  });

  const modelsQ = useQuery({
    queryKey: ["forecast-models"],
    queryFn: api.forecastModels,
    enabled: tab === "models" || tab === "evidence",
  });

  const activeBtModel = btModel || overviewQ.data?.selected_model || "gbr_pooled";

  const btQ = useQuery({
    queryKey: ["forecast-bt", activeBtModel, btSplit, btHorizon, btCity],
    queryFn: () =>
      api.forecastBacktesting({
        model: activeBtModel,
        split: btSplit,
        horizon: btHorizon,
        city: btCity || undefined,
      }),
    enabled: tab === "models",
  });

  const finQ = useQuery({
    queryKey: ["forecast-fin", horizon, scenario, city],
    queryFn: () => api.forecastFinancialOutlook(horizon, scenario, city || undefined),
    enabled: tab === "markets" || tab === "financial" || tab === "demand",
  });

  const storeOptions = useMemo(() => {
    const all = overviewQ.data?.available_stores ?? [];
    return city ? all.filter((s) => s.city === city) : all;
  }, [overviewQ.data, city]);

  // Primary Demand Outlook ECharts option
  const demandChartOption = useMemo<EChartsCoreOption>(() => {
    const d = demandQ.data;
    if (!d) return {};

    const hist = d.historical;
    const fc = d.forecast;
    const xDates = [...hist.map((h) => h.night_date), ...fc.map((f) => f.night_date)];
    const xLabels = xDates.map(formatShortDate);
    const nHist = hist.length;

    const actualSeries: (number | null)[] = [
      ...hist.map((h) => h.orders),
      ...fc.map(() => null),
    ];

    // Bridge last historical point so forecast line joins visually without faking an actual
    const lastActual = nHist > 0 ? hist[nHist - 1].orders : null;
    const fcPointSeries: (number | null)[] = [
      ...hist.map((_, i) => (i === nHist - 1 ? lastActual : null)),
      ...fc.map((f) => f.y_pred),
    ];

    const lo95Series: (number | null)[] = [
      ...hist.map(() => null),
      ...fc.map((f) => f.lo_95),
    ];
    const span95Series: (number | null)[] = [
      ...hist.map(() => null),
      ...fc.map((f) => Number((f.hi_95 - f.lo_95).toFixed(2))),
    ];
    const lo80Series: (number | null)[] = [
      ...hist.map(() => null),
      ...fc.map((f) => f.lo_80),
    ];
    const span80Series: (number | null)[] = [
      ...hist.map(() => null),
      ...fc.map((f) => Number((f.hi_80 - f.lo_80).toFixed(2))),
    ];

    const beLine = d.be_orders_total_per_night;
    const yMaxData = Math.max(
      ...hist.map((h) => h.orders),
      ...fc.map((f) => f.hi_95),
      beLine ?? 0
    );
    const yMax = Math.ceil((yMaxData * 1.14) / 100) * 100;

    return {
      animation: false,
      grid: { left: 56, right: 24, top: 64, bottom: 44 },
      legend: {
        top: 6,
        left: 0,
        itemWidth: 14,
        itemHeight: 8,
        textStyle: { color: "#26384A", fontSize: 11 },
        data: [
          { name: "Observed Orders", icon: "roundRect", itemStyle: { color: "#101C2B" } },
          { name: "Forecast Point", icon: "circle", itemStyle: { color: "#946C29" } },
          { name: "80% Interval (approx.)", icon: "rect", itemStyle: { color: "rgba(199,173,128,0.55)" } },
          { name: "95% Interval (approx.)", icon: "rect", itemStyle: { color: "rgba(92,107,124,0.32)" } },
        ],
      },
      tooltip: {
        trigger: "axis",
        backgroundColor: "#101C2B",
        borderColor: "#C7AD80",
        borderWidth: 1,
        textStyle: { color: "#F4F3EF", fontSize: 11.5 },
        formatter: (params: unknown) => {
          const list = Array.isArray(params) ? params : [];
          if (!list.length) return "";
          const idx = (list[0] as { dataIndex: number }).dataIndex;
          const dt = xDates[idx];
          if (idx < nHist) {
            const h = hist[idx];
            return [
              `<div style="font-weight:600;color:#DFD0B4;margin-bottom:4px">${dt} · Observed</div>`,
              `Orders: <b>${formatDecimal(h.orders, 0)}</b>`,
              `Density: <b>${formatDecimal(h.density_per_store_night, 2)}</b> / store-night`,
            ].join("<br/>");
          }
          const f = fc[idx - nHist];
          return [
            `<div style="font-weight:600;color:#DFD0B4;margin-bottom:4px">${dt} · Forecast (h=+${f.step})</div>`,
            `Point Forecast: <b>${formatDecimal(f.y_pred, 1)}</b> (${formatDecimal(f.density_per_store_night, 2)}/sn)`,
            `80% Range: ${formatDecimal(f.lo_80, 1)} – ${formatDecimal(f.hi_80, 1)}`,
            `95% Range: ${formatDecimal(f.lo_95, 1)} – ${formatDecimal(f.hi_95, 1)}`,
            beLine !== null ? `Break-Even (Scen A): ${formatDecimal(beLine, 1)}/night` : "",
          ]
            .filter(Boolean)
            .join("<br/>");
        },
      },
      xAxis: {
        type: "category",
        data: xLabels,
        axisLine: { lineStyle: { color: "#DDD9CE" } },
        axisLabel: { color: "#5C6B7C", fontSize: 10.5, interval: Math.max(0, Math.floor(xLabels.length / 10) - 1) },
      },
      yAxis: {
        type: "value",
        min: 0,
        max: yMax,
        name: "Orders / night",
        nameGap: 14,
        nameTextStyle: { color: "#5C6B7C", fontSize: 10.5, align: "left", padding: [0, 0, 0, -28] },
        splitLine: { lineStyle: { color: "#ECE9E1" } },
        axisLabel: { color: "#5C6B7C", fontSize: 10.5 },
      },
      series: [
        {
          name: "lo95_base",
          type: "line",
          stack: "ci95",
          symbol: "none",
          lineStyle: { opacity: 0 },
          silent: true,
          tooltip: { show: false },
          data: lo95Series,
        },
        {
          name: "95% Interval (approx.)",
          type: "line",
          stack: "ci95",
          symbol: "none",
          lineStyle: { opacity: 0 },
          itemStyle: { color: "rgba(92,107,124,0.32)" },
          areaStyle: { color: "rgba(92,107,124,0.16)" },
          data: span95Series,
        },
        {
          name: "lo80_base",
          type: "line",
          stack: "ci80",
          symbol: "none",
          lineStyle: { opacity: 0 },
          silent: true,
          tooltip: { show: false },
          data: lo80Series,
        },
        {
          name: "80% Interval (approx.)",
          type: "line",
          stack: "ci80",
          symbol: "none",
          lineStyle: { opacity: 0 },
          itemStyle: { color: "rgba(199,173,128,0.55)" },
          areaStyle: { color: "rgba(199,173,128,0.36)" },
          data: span80Series,
        },
        {
          name: "Observed Orders",
          type: "line",
          symbol: "none",
          lineStyle: { color: "#101C2B", width: 2 },
          itemStyle: { color: "#101C2B" },
          data: actualSeries,
          markLine: {
            silent: true,
            symbol: "none",
            data: [
              ...(nHist > 0
                ? [
                    {
                      xAxis: xLabels[nHist - 1],
                      lineStyle: { color: "#687789", type: "dotted", width: 1.5 },
                      label: {
                        formatter: "Origin · 22 Nov",
                        color: "#5C6B7C",
                        fontSize: 10,
                        rotate: 0,
                        position: "end",
                        distance: 6,
                      },
                    },
                  ]
                : []),
              ...(beLine !== null
                ? [
                    {
                      yAxis: beLine,
                      lineStyle: { color: "#B34040", type: "dashed", width: 1.5 },
                      label: {
                        formatter: `BE (Scen A): ${formatDecimal(beLine, 0)}/night`,
                        color: "#8F2E2E",
                        fontSize: 10,
                        position: "insideStartTop",
                      },
                    },
                  ]
                : []),
            ],
          },
        },
        {
          name: "Forecast Point",
          type: "line",
          symbol: "circle",
          symbolSize: 5,
          lineStyle: { color: "#946C29", width: 2.2, type: "dashed" },
          itemStyle: { color: "#946C29" },
          data: fcPointSeries,
        },
      ],
    };
  }, [demandQ.data]);

  // Model Comparison WAPE Bar Chart
  const modelBarOption = useMemo<EChartsCoreOption>(() => {
    const mData = modelsQ.data;
    if (!mData) return {};
    const names = Object.keys(mData.model_metadata);
    const val7 = mData.models.filter((r) => r.split === "validation" && r.horizon_days === 7);
    const hold7 = mData.models.filter((r) => r.split === "holdout" && r.horizon_days === 7);

    const valMap = new Map(val7.map((r) => [r.model_name, r.wape_pct ?? 0]));
    const holdMap = new Map(hold7.map((r) => [r.model_name, r.wape_pct ?? 0]));
    const ordered = [...names].sort((a, b) => (valMap.get(a) ?? 999) - (valMap.get(b) ?? 999));

    return {
      animation: false,
      grid: { left: 170, right: 28, top: 38, bottom: 32 },
      legend: {
        top: 4,
        left: 0,
        textStyle: { color: "#26384A", fontSize: 11 },
      },
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        backgroundColor: "#101C2B",
        borderColor: "#C7AD80",
        borderWidth: 1,
        textStyle: { color: "#F4F3EF", fontSize: 11.5 },
        valueFormatter: (v: unknown) => `${Number(v).toFixed(2)}% WAPE`,
      },
      xAxis: {
        type: "value",
        name: "WAPE % (lower is better)",
        nameLocation: "middle",
        nameGap: 20,
        nameTextStyle: { color: "#5C6B7C", fontSize: 10.5 },
        axisLabel: { color: "#5C6B7C", fontSize: 10.5, formatter: "{value}%" },
        splitLine: { lineStyle: { color: "#ECE9E1" } },
      },
      yAxis: {
        type: "category",
        inverse: true,
        data: ordered.map((n) => mData.model_metadata[n]?.label ?? n),
        axisLine: { lineStyle: { color: "#DDD9CE" } },
        axisLabel: { color: "#101C2B", fontSize: 11 },
      },
      series: [
        {
          name: "Validation 7d WAPE",
          type: "bar",
          barMaxWidth: 14,
          itemStyle: { color: "#26384A" },
          data: ordered.map((n) => Number((valMap.get(n) ?? 0).toFixed(2))),
        },
        {
          name: "Holdout 7d WAPE (unseen)",
          type: "bar",
          barMaxWidth: 14,
          itemStyle: { color: "#C7AD80" },
          data: ordered.map((n) => Number((holdMap.get(n) ?? 0).toFixed(2))),
        },
      ],
    };
  }, [modelsQ.data]);

  // Backtesting Actual vs Predicted ECharts Line Chart
  const backtestOption = useMemo<EChartsCoreOption>(() => {
    const b = btQ.data;
    if (!b || !b.daily_series.length) return {};
    return {
      animation: false,
      grid: { left: 50, right: 20, top: 38, bottom: 38 },
      legend: {
        top: 4,
        left: 0,
        textStyle: { color: "#26384A", fontSize: 11 },
      },
      tooltip: {
        trigger: "axis",
        backgroundColor: "#101C2B",
        borderColor: "#C7AD80",
        borderWidth: 1,
        textStyle: { color: "#F4F3EF", fontSize: 11.5 },
      },
      xAxis: {
        type: "category",
        data: b.daily_series.map((r) => formatShortDate(r.night_date)),
        axisLine: { lineStyle: { color: "#DDD9CE" } },
        axisLabel: { color: "#5C6B7C", fontSize: 10.5 },
      },
      yAxis: {
        type: "value",
        scale: true,
        splitLine: { lineStyle: { color: "#ECE9E1" } },
        axisLabel: { color: "#5C6B7C", fontSize: 10.5 },
      },
      series: [
        {
          name: "Actual Orders",
          type: "line",
          symbol: "circle",
          symbolSize: 5,
          lineStyle: { color: "#101C2B", width: 2 },
          itemStyle: { color: "#101C2B" },
          data: b.daily_series.map((r) => r.y_true),
        },
        {
          name: "Predicted Orders",
          type: "line",
          symbol: "circle",
          symbolSize: 5,
          lineStyle: { color: "#946C29", width: 2, type: "dashed" },
          itemStyle: { color: "#946C29" },
          data: b.daily_series.map((r) => r.y_pred),
        },
      ],
    };
  }, [btQ.data]);

  // Financial Scenarios A / B / C Chart
  const scenarioChartOption = useMemo<EChartsCoreOption>(() => {
    const scens = finQ.data?.scenario_comparison ?? [];
    if (!scens.length) return {};
    return {
      animation: false,
      grid: { left: 68, right: 20, top: 38, bottom: 38 },
      legend: {
        top: 4,
        left: 0,
        textStyle: { color: "#26384A", fontSize: 11 },
      },
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        backgroundColor: "#101C2B",
        borderColor: "#C7AD80",
        borderWidth: 1,
        textStyle: { color: "#F4F3EF", fontSize: 11.5 },
        valueFormatter: (v: unknown) => formatInr(Number(v), 0),
      },
      xAxis: {
        type: "category",
        data: scens.map((s) => `Scenario ${s.refund_scenario}`),
        axisLine: { lineStyle: { color: "#DDD9CE" } },
        axisLabel: { color: "#101C2B", fontSize: 11 },
      },
      yAxis: {
        type: "value",
        splitLine: { lineStyle: { color: "#ECE9E1" } },
        axisLabel: { color: "#5C6B7C", fontSize: 10.5, formatter: (v: number) => formatInrCompact(v) },
      },
      series: [
        {
          name: "CM Before Fixed Costs",
          type: "bar",
          barMaxWidth: 36,
          itemStyle: { color: "#216B53" },
          data: scens.map((s) => s.cm_before_fixed_inr),
        },
        {
          name: "Fixed Store Costs",
          type: "bar",
          barMaxWidth: 36,
          itemStyle: { color: "#26384A" },
          data: scens.map((s) => s.fixed_costs_inr),
        },
        {
          name: "CM After Fixed Costs",
          type: "bar",
          barMaxWidth: 36,
          itemStyle: { color: "#B34040" },
          data: scens.map((s) => s.cm_after_fixed_inr),
        },
      ],
    };
  }, [finQ.data]);

  if (overviewQ.isLoading || demandQ.isLoading) return <PageLoading rows={3} />;
  if (overviewQ.isError) return <ErrorState message={(overviewQ.error as Error).message} />;
  if (demandQ.isError) return <ErrorState message={(demandQ.error as Error).message} />;

  const ov = overviewQ.data!;
  const headlineRow: ForecastFinancialRow | undefined =
    horizon === 7 ? ov.forecast_7d_overall_a : ov.forecast_14d_overall_a;

  const selectedFinRow: ForecastFinancialRow | null =
    city && finQ.data
      ? finQ.data.cities.find((c) => c.city === city) ?? null
      : finQ.data?.overall ?? headlineRow ?? null;

  return (
    <div className="space-y-5">
      {/* Executive Midnight Navy Masthead */}
      <section className="bg-[#101C2B] text-white border border-[#101C2B] border-t-2 border-t-[#C7AD80] p-6">
        <div className="flex flex-wrap items-start justify-between gap-4 border-b border-white/10 pb-4">
          <div className="max-w-3xl">
            <div className="flex flex-wrap items-center gap-2 mb-2">
              <span className="eyebrow text-[#C7AD80]">Phase 8A · Predictive Demand Intelligence</span>
              <Badge tone="champagne">Historical-Origin Forecast · Not Live Feed</Badge>
            </div>
            <h2 className="text-[20px] sm:text-[23px] font-semibold tracking-tight leading-snug text-white">
              Projected night demand remains below break-even under current unit economics.
            </h2>
            <p className="mt-1.5 text-[12.5px] text-[#B6C4D4] leading-relaxed">
              Chronologically backtested {horizon}-night projections from cutoff{" "}
              <strong className="text-white tabular-nums">{ov.data_origin} IST</strong> (first projected night:{" "}
              <strong className="text-white tabular-nums">2026-11-23 IST</strong>). Model selected strictly on validation
              WAPE without seeing the 14-night holdout. Conditional contribution outputs reuse{" "}
              <code className="text-[#DFD0B4] text-[11.5px]">simulator.compute_scenario</code>.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 shrink-0">
            <a
              href={api.forecastExportCsvUrl(horizon)}
              className="inline-flex items-center gap-1.5 border border-[#C7AD80]/60 bg-[#17273B] px-3 py-1.5 text-[11.5px] font-medium text-[#DFD0B4] hover:bg-[#C7AD80] hover:text-[#101C2B] transition-colors"
            >
              <Download className="h-3.5 w-3.5" /> Forecast CSV ({horizon}d)
            </a>
            <a
              href={api.forecastBacktestingCsvUrl}
              className="inline-flex items-center gap-1.5 border border-white/20 bg-white/[0.06] px-3 py-1.5 text-[11.5px] font-medium text-[#CBD5E1] hover:border-[#C7AD80]/60 hover:text-white transition-colors"
            >
              <Download className="h-3.5 w-3.5" /> Backtest CSV
            </a>
          </div>
        </div>

        <div className="mt-5 grid grid-cols-2 lg:grid-cols-4 gap-6">
          <MetricStripItem
            dark
            label={`${horizon}d Projected Orders (Portfolio)`}
            value={formatCount(headlineRow?.forecast_orders_total)}
            subtext={`${headlineRow?.operating_store_nights ?? 0} eligible store-nights`}
          />
          <MetricStripItem
            dark
            label="Projected Order Density"
            value={`${formatDecimal(headlineRow?.forecast_density_per_sn, 2)} / sn`}
            subtext={`vs. ${formatDecimal(headlineRow?.be_orders_continuous, 2)} cont. BE (${headlineRow?.be_orders_rounded ?? "—"} target)`}
            tone="warning"
          />
          <MetricStripItem
            dark
            label={`${horizon}d Conditional CM (Scen A)`}
            value={formatInrCompact(headlineRow?.cm_after_fixed_inr)}
            subtext={`${formatInr(headlineRow?.cm_per_order_inr, 2)} / order · Not net profit`}
            tone={(headlineRow?.cm_after_fixed_inr ?? 0) < 0 ? "negative" : "positive"}
          />
          <MetricStripItem
            dark
            label={`Selected Model · Holdout 7d WAPE`}
            value={formatPct(ov.holdout_7d.wape_pct, 2)}
            subtext={`${ov.selected_model_label} · MAE ${formatDecimal(ov.holdout_7d.mae, 2)}`}
          />
        </div>
      </section>

      {/* Analytical Scope & Tab Bar */}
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

          <div className="flex flex-wrap items-center gap-2 text-[11.5px]">
            <div className="inline-flex border border-[#DDD9CE] bg-white">
              {([7, 14] as const).map((h) => (
                <button
                  key={h}
                  type="button"
                  onClick={() => setHorizon(h)}
                  className={cn(
                    "px-2.5 py-1 text-[11.5px] font-semibold transition-colors",
                    horizon === h ? "bg-[#101C2B] text-white" : "text-[#26384A] hover:bg-[#F4F3EF]"
                  )}
                >
                  {h} Nights
                </button>
              ))}
            </div>

            <select
              aria-label="Filter forecast city"
              value={city}
              onChange={(e) => {
                setCity(e.target.value);
                setStoreId("");
              }}
              className="border border-[#DDD9CE] bg-white px-2 py-1 text-[11.5px] text-[#101C2B]"
            >
              <option value="">All 4 Markets</option>
              {ov.available_cities.map((c) => (
                <option key={c} value={c}>{c}</option>
              ))}
            </select>

            {tab === "demand" && (
              <select
                aria-label="Filter forecast store"
                value={storeId}
                onChange={(e) => setStoreId(e.target.value)}
                className="border border-[#DDD9CE] bg-white px-2 py-1 text-[11.5px] text-[#101C2B]"
              >
                <option value="">All Eligible Stores</option>
                {storeOptions.map((s) => (
                  <option key={s.store_id} value={s.store_id}>
                    {s.store_id} ({s.city})
                  </option>
                ))}
              </select>
            )}

            {(tab === "markets" || tab === "financial") && (
              <select
                aria-label="Select refund scenario"
                value={scenario}
                onChange={(e) => setScenario(e.target.value as RefundScenario)}
                className="border border-[#DDD9CE] bg-white px-2 py-1 text-[11.5px] text-[#101C2B]"
              >
                <option value="A">{SCENARIO_LABEL.A}</option>
                <option value="B">{SCENARIO_LABEL.B}</option>
                <option value="C">{SCENARIO_LABEL.C}</option>
              </select>
            )}
          </div>
        </div>

        {/* ── TAB A: DEMAND OUTLOOK ────────────────────────────────────────── */}
        {tab === "demand" && demandQ.data && (
          <div className="p-5 space-y-5">
            <SectionHeader
              eyebrow="Historical vs. Projected Store-Night Demand"
              title={`${demandQ.data.city}${storeId ? ` · ${storeId}` : ""} — ${horizon}-Night Outlook (${demandQ.data.store_count} store${demandQ.data.store_count > 1 ? "s" : ""})`}
              subtitle={`Origin ${demandQ.data.origin_date} IST · Model: ${demandQ.data.model_name} · Shaded bands are approximate validation-residual intervals.`}
              action={
                selectedFinRow ? (
                  <RiskBadge risk={selectedFinRow.risk_classification} />
                ) : null
              }
            />

            <EChart option={demandChartOption} height={360} />

            <div className="flex items-start gap-2 border border-[#E4D2B0] bg-[#F8F2E6] px-3.5 py-2.5 text-[11.5px] text-[#73521A]">
              <Info className="h-4 w-4 shrink-0 mt-0.5" />
              <div>
                <strong>Interval Methodology:</strong> {demandQ.data.interval_note} Holdout 7d empirical store-level
                coverage was <strong>{formatPct(ov.holdout_coverage_80_pct, 2)}</strong> (nominal 80%) and{" "}
                <strong>{formatPct(ov.holdout_coverage_95_pct, 2)}</strong> (nominal 95%).
              </div>
            </div>

            <div className="overflow-x-auto border border-[#DDD9CE]">
              <table className="w-full text-[12px]">
                <thead className="bg-[#F4F3EF] text-[#5C6B7C] uppercase text-[10.5px] tracking-[0.05em]">
                  <tr>
                    <th className="px-3 py-2 text-left font-semibold">Projected Night (IST)</th>
                    <th className="px-3 py-2 text-right font-semibold">Horizon</th>
                    <th className="px-3 py-2 text-right font-semibold">Point Forecast</th>
                    <th className="px-3 py-2 text-right font-semibold">Density / Store-Night</th>
                    <th className="px-3 py-2 text-right font-semibold">80% Range (Approx.)</th>
                    <th className="px-3 py-2 text-right font-semibold">95% Range (Approx.)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#ECE9E1] tabular-nums">
                  {demandQ.data.forecast.map((r) => (
                    <tr key={r.night_date} className="hover:bg-[#F4F3EF]/50">
                      <td className="px-3 py-2 font-medium text-[#101C2B]">{r.night_date}</td>
                      <td className="px-3 py-2 text-right text-[#5C6B7C]">+{r.step}d</td>
                      <td className="px-3 py-2 text-right font-semibold text-[#101C2B]">{formatDecimal(r.y_pred, 1)}</td>
                      <td className="px-3 py-2 text-right text-[#26384A]">{formatDecimal(r.density_per_store_night, 2)}</td>
                      <td className="px-3 py-2 text-right text-[#5C6B7C]">
                        {formatDecimal(r.lo_80, 1)} – {formatDecimal(r.hi_80, 1)}
                      </td>
                      <td className="px-3 py-2 text-right text-[#5C6B7C]">
                        {formatDecimal(r.lo_95, 1)} – {formatDecimal(r.hi_95, 1)}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* ── TAB B: MARKET OUTLOOK ────────────────────────────────────────── */}
        {tab === "markets" && (
          <div className="p-5 space-y-6">
            {finQ.isLoading ? (
              <PageLoading rows={1} />
            ) : finQ.isError ? (
              <ErrorState message={(finQ.error as Error).message} />
            ) : !finQ.data ? (
              <EmptyState title="No market outlook" description="Run the forecasting pipeline to generate store-level risk outputs." />
            ) : (
              <>
                <SectionHeader
                  eyebrow="City-Level Break-Even Risk Screening"
                  title={`Market Demand vs. Break-Even (${horizon} Nights · ${SCENARIO_LABEL[scenario]})`}
                  subtitle="Classifications compare the 80% forecast density range against break-even — no fabricated probabilities or automatic store-closure directives."
                />
                <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
                  {finQ.data.cities.map((c) => (
                    <div key={c.entity_id} className="border border-[#DDD9CE] border-t-2 border-t-[#101C2B] bg-white p-4">
                      <div className="flex items-start justify-between gap-2 mb-2">
                        <div>
                          <div className="text-[13.5px] font-semibold text-[#101C2B]">{c.city}</div>
                          <div className="text-[11px] text-[#5C6B7C] tabular-nums">{c.operating_store_nights} store-nights</div>
                        </div>
                        <RiskBadge risk={c.risk_classification} />
                      </div>
                      <div className="mt-3 space-y-1.5 text-[12px] tabular-nums">
                        <div className="flex justify-between">
                          <span className="text-[#5C6B7C]">Hist. / Fc. Density</span>
                          <span className="font-semibold text-[#101C2B]">
                            {formatDecimal(c.hist_density_per_sn, 2)} → {formatDecimal(c.forecast_density_per_sn, 2)}
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-[#5C6B7C]">Break-Even (Cont.)</span>
                          <span className="text-[#26384A]">
                            {formatDecimal(c.be_orders_continuous, 2)} ({c.be_orders_rounded ?? "—"} target)
                          </span>
                        </div>
                        <div className="flex justify-between">
                          <span className="text-[#5C6B7C]">Gap vs. BE</span>
                          <span className={cn("font-semibold", (c.density_gap_to_be ?? 0) < 0 ? "text-[#B34040]" : "text-[#216B53]")}>
                            {formatDecimal(c.density_gap_to_be, 2, true)} / sn
                          </span>
                        </div>
                        <div className="flex justify-between border-t border-[#ECE9E1] pt-1.5 mt-1.5">
                          <span className="text-[#5C6B7C]">Conditional CM</span>
                          <span className={cn("font-semibold", c.cm_after_fixed_inr < 0 ? "text-[#B34040]" : "text-[#216B53]")}>
                            {formatInrCompact(c.cm_after_fixed_inr)}
                          </span>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>

                <div>
                  <SectionHeader
                    eyebrow="Store-Level Watchlist"
                    title={`${finQ.data.stores.length} Night-Enabled Store${finQ.data.stores.length > 1 ? "s" : ""}`}
                    subtitle="Risk badge checks whether 80% store density range sits entirely above, overlaps, or falls entirely below break-even."
                  />
                  <div className="overflow-x-auto border border-[#DDD9CE]">
                    <table className="w-full text-[12px]">
                      <thead className="bg-[#F4F3EF] text-[#5C6B7C] uppercase text-[10.5px] tracking-[0.05em]">
                        <tr>
                          <th className="px-3 py-2 text-left font-semibold">Store</th>
                          <th className="px-3 py-2 text-left font-semibold">City</th>
                          <th className="px-3 py-2 text-right font-semibold">Hist. / sn</th>
                          <th className="px-3 py-2 text-right font-semibold">Forecast / sn</th>
                          <th className="px-3 py-2 text-right font-semibold">80% Range / sn</th>
                          <th className="px-3 py-2 text-right font-semibold">BE Cont.</th>
                          <th className="px-3 py-2 text-right font-semibold">Gap</th>
                          <th className="px-3 py-2 text-right font-semibold">Cond. CM</th>
                          <th className="px-3 py-2 text-right font-semibold">Risk Band</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#ECE9E1] tabular-nums">
                        {finQ.data.stores.map((s) => (
                          <tr key={s.entity_id} className="hover:bg-[#F4F3EF]/50">
                            <td className="px-3 py-2 font-semibold text-[#101C2B]">{s.entity_id}</td>
                            <td className="px-3 py-2 text-[#26384A]">{s.city}</td>
                            <td className="px-3 py-2 text-right text-[#5C6B7C]">{formatDecimal(s.hist_density_per_sn, 2)}</td>
                            <td className="px-3 py-2 text-right font-semibold text-[#101C2B]">{formatDecimal(s.forecast_density_per_sn, 2)}</td>
                            <td className="px-3 py-2 text-right text-[#5C6B7C]">
                              {formatDecimal(s.forecast_lo80_density, 2)} – {formatDecimal(s.forecast_hi80_density, 2)}
                            </td>
                            <td className="px-3 py-2 text-right text-[#26384A]">{formatDecimal(s.be_orders_continuous, 2)}</td>
                            <td className={cn("px-3 py-2 text-right font-semibold", (s.density_gap_to_be ?? 0) < 0 ? "text-[#B34040]" : "text-[#216B53]")}>
                              {formatDecimal(s.density_gap_to_be, 2, true)}
                            </td>
                            <td className={cn("px-3 py-2 text-right font-semibold", s.cm_after_fixed_inr < 0 ? "text-[#B34040]" : "text-[#216B53]")}>
                              {formatInr(s.cm_after_fixed_inr, 0)}
                            </td>
                            <td className="px-3 py-2 text-right">
                              <RiskBadge risk={s.risk_classification} />
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {/* ── TAB C: MODEL PERFORMANCE ─────────────────────────────────────── */}
        {tab === "models" && (
          <div className="p-5 space-y-6">
            {modelsQ.isLoading ? (
              <PageLoading rows={2} />
            ) : modelsQ.isError ? (
              <ErrorState message={(modelsQ.error as Error).message} />
            ) : !modelsQ.data ? null : (
              <>
                <div className="flex items-start gap-2.5 border border-[#E4D2B0] bg-[#F8F2E6] px-4 py-3 text-[12px] text-[#73521A]">
                  <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5" />
                  <div>
                    <strong>Honest Benchmark Note:</strong>{" "}
                    <code className="font-mono text-[11px]">{modelsQ.data.selected_model}</code> won model selection on
                    chronological validation 7d WAPE (<strong>14.73%</strong> vs. <strong>14.74%</strong> for{" "}
                    <code className="font-mono text-[11px]">historical_mean</code>, a modest{" "}
                    <strong>+0.11%</strong> edge; on the unseen holdout, <strong>+2.38%</strong> at 7d and{" "}
                    <strong>+3.37%</strong> at 14d). Because post-launch weekday demand is nearly flat across the 8-week
                    window, simple averages remain highly competitive.
                  </div>
                </div>

                <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
                  <div>
                    <SectionHeader
                      eyebrow="Out-of-Sample Error Comparison"
                      title="7-Day WAPE: Validation vs. Unseen Holdout"
                      subtitle="Final 14-night holdout (2026-11-09 to 2026-11-22) was strictly excluded from model selection."
                    />
                    <EChart option={modelBarOption} height={310} />
                  </div>

                  <div>
                    <SectionHeader
                      eyebrow="Diagnostic Backtest Explorer"
                      title="Actual vs. Predicted Daily Orders"
                      action={
                        <div className="flex flex-wrap gap-1.5 text-[11px]">
                          <select
                            aria-label="Backtest model"
                            value={activeBtModel}
                            onChange={(e) => setBtModel(e.target.value)}
                            className="border border-[#DDD9CE] bg-white px-2 py-0.5 text-[#101C2B]"
                          >
                            {Object.entries(modelsQ.data.model_metadata).map(([k, v]) => (
                              <option key={k} value={k}>{v.label}</option>
                            ))}
                          </select>
                          <select
                            aria-label="Backtest split"
                            value={btSplit}
                            onChange={(e) => setBtSplit(e.target.value as "validation" | "holdout")}
                            className="border border-[#DDD9CE] bg-white px-2 py-0.5 text-[#101C2B]"
                          >
                            <option value="holdout">Holdout</option>
                            <option value="validation">Validation</option>
                          </select>
                          <select
                            aria-label="Backtest horizon"
                            value={btHorizon}
                            onChange={(e) => setBtHorizon(Number(e.target.value) as 1 | 7 | 14)}
                            className="border border-[#DDD9CE] bg-white px-2 py-0.5 text-[#101C2B]"
                          >
                            <option value={1}>1d</option>
                            <option value={7}>7d</option>
                            <option value={14}>14d</option>
                          </select>
                          <select
                            aria-label="Backtest city"
                            value={btCity}
                            onChange={(e) => setBtCity(e.target.value)}
                            className="border border-[#DDD9CE] bg-white px-2 py-0.5 text-[#101C2B]"
                          >
                            <option value="">All Cities</option>
                            {ov.available_cities.map((c) => (
                              <option key={c} value={c}>{c}</option>
                            ))}
                          </select>
                        </div>
                      }
                    />
                    {btQ.data ? (
                      <>
                        <div className="mb-2 flex flex-wrap gap-4 text-[11.5px] text-[#5C6B7C] tabular-nums">
                          <span>Store-nights: <strong className="text-[#101C2B]">{btQ.data.metrics.n}</strong></span>
                          <span>MAE: <strong className="text-[#101C2B]">{formatDecimal(btQ.data.metrics.mae, 2)}</strong></span>
                          <span>RMSE: <strong className="text-[#101C2B]">{formatDecimal(btQ.data.metrics.rmse, 2)}</strong></span>
                          <span>WAPE: <strong className="text-[#101C2B]">{formatPct(btQ.data.metrics.wape_pct, 2)}</strong></span>
                          <span>Bias: <strong className="text-[#101C2B]">{formatDecimal(btQ.data.metrics.bias, 2, true)}</strong></span>
                        </div>
                        <EChart option={backtestOption} height={275} />
                      </>
                    ) : (
                      <PageLoading rows={1} />
                    )}
                  </div>
                </div>

                <div>
                  <SectionHeader
                    eyebrow="Full Benchmark Register"
                    title="All 7 Models · Validation vs. Holdout (7d & 14d)"
                    subtitle="Lower MAE, RMSE, and WAPE are better. Positive Δ vs. Mean indicates improvement over Historical Mean."
                  />
                  <div className="overflow-x-auto border border-[#DDD9CE]">
                    <table className="w-full text-[12px]">
                      <thead className="bg-[#F4F3EF] text-[#5C6B7C] uppercase text-[10.5px] tracking-[0.05em]">
                        <tr>
                          <th className="px-3 py-2 text-left font-semibold">Model</th>
                          <th className="px-3 py-2 text-left font-semibold">Family</th>
                          <th className="px-3 py-2 text-left font-semibold">Split</th>
                          <th className="px-3 py-2 text-right font-semibold">Horizon</th>
                          <th className="px-3 py-2 text-right font-semibold">n</th>
                          <th className="px-3 py-2 text-right font-semibold">MAE</th>
                          <th className="px-3 py-2 text-right font-semibold">RMSE</th>
                          <th className="px-3 py-2 text-right font-semibold">WAPE</th>
                          <th className="px-3 py-2 text-right font-semibold">Bias</th>
                          <th className="px-3 py-2 text-right font-semibold">Δ vs. Mean</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#ECE9E1] tabular-nums">
                        {modelsQ.data.models
                          .filter((r) => r.horizon_days === 7 || r.horizon_days === 14)
                          .map((r) => {
                            const isSel = r.model_name === modelsQ.data.selected_model;
                            return (
                              <tr
                                key={`${r.model_name}-${r.split}-${r.horizon_days}`}
                                className={cn("hover:bg-[#F4F3EF]/50", isSel && "bg-[#F8F2E6]/40")}
                              >
                                <td className="px-3 py-2 font-medium text-[#101C2B]">
                                  {r.label}{" "}
                                  {isSel && <Badge tone="champagne">Selected</Badge>}
                                </td>
                                <td className="px-3 py-2 text-[#5C6B7C]">{r.family}</td>
                                <td className="px-3 py-2 capitalize text-[#26384A]">{r.split}</td>
                                <td className="px-3 py-2 text-right text-[#5C6B7C]">{r.horizon_days}d</td>
                                <td className="px-3 py-2 text-right text-[#5C6B7C]">{r.n}</td>
                                <td className="px-3 py-2 text-right">{formatDecimal(r.mae, 2)}</td>
                                <td className="px-3 py-2 text-right">{formatDecimal(r.rmse, 2)}</td>
                                <td className="px-3 py-2 text-right font-semibold text-[#101C2B]">{formatPct(r.wape_pct, 2)}</td>
                                <td className="px-3 py-2 text-right">{formatDecimal(r.bias, 2, true)}</td>
                                <td
                                  className={cn(
                                    "px-3 py-2 text-right font-semibold",
                                    (r.wape_improvement_vs_mean_pct ?? 0) > 0
                                      ? "text-[#216B53]"
                                      : (r.wape_improvement_vs_mean_pct ?? 0) < 0
                                      ? "text-[#B34040]"
                                      : "text-[#5C6B7C]"
                                  )}
                                >
                                  {formatPct(r.wape_improvement_vs_mean_pct, 2, true)}
                                </td>
                              </tr>
                            );
                          })}
                      </tbody>
                    </table>
                  </div>
                </div>
              </>
            )}
          </div>
        )}

        {/* ── TAB D: FINANCIAL OUTLOOK ─────────────────────────────────────── */}
        {tab === "financial" && (
          <div className="p-5 space-y-6">
            {finQ.isLoading ? (
              <PageLoading rows={2} />
            ) : finQ.isError ? (
              <ErrorState message={(finQ.error as Error).message} />
            ) : !finQ.data ? null : (
              <>
                <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
                  <div>
                    <SectionHeader
                      eyebrow="Conditional Financial Projection"
                      title={`${finQ.data.city_filter} — ${horizon}-Night Summary (${SCENARIO_LABEL[scenario]})`}
                      subtitle="Calculated directly by src.dashboard.simulator.compute_scenario using observed store unit economics."
                    />
                    {selectedFinRow && (
                      <div className="overflow-x-auto border border-[#DDD9CE]">
                        <table className="w-full text-[12.5px]">
                          <tbody className="divide-y divide-[#ECE9E1] tabular-nums">
                            {[
                              ["Operating Store-Nights", formatCount(selectedFinRow.operating_store_nights)],
                              ["Projected Delivered Orders", formatDecimal(selectedFinRow.forecast_orders_total, 1)],
                              ["Gross GMV", formatInr(selectedFinRow.gross_gmv_inr, 2)],
                              ["Net Revenue (official formula + refund adj.)", formatInr(selectedFinRow.net_revenue_inr, 2)],
                              ["Variable Costs (rider + ₹7 packaging)", formatInr(selectedFinRow.variable_costs_inr, 2)],
                              ["Contribution Before Fixed Costs", formatInr(selectedFinRow.cm_before_fixed_inr, 2)],
                              ["Fixed Night Store Costs (₹2,300 / sn)", formatInr(selectedFinRow.fixed_costs_inr, 2)],
                              ["Contribution After Fixed Costs", formatInr(selectedFinRow.cm_after_fixed_inr, 2)],
                              ["Contribution per Order", formatInr(selectedFinRow.cm_per_order_inr, 2)],
                              [
                                "Break-Even Density (Cont. / Target)",
                                `${formatDecimal(selectedFinRow.be_orders_continuous, 2)} / ${selectedFinRow.be_orders_rounded ?? "—"} orders/sn`,
                              ],
                              ["Projected Gap vs. Break-Even", `${formatDecimal(selectedFinRow.density_gap_to_be, 2, true)} orders/sn`],
                            ].map(([label, value]) => {
                              const isTotal = label === "Contribution After Fixed Costs";
                              return (
                                <tr key={label} className={cn(isTotal && "bg-[#F4F3EF] font-semibold")}>
                                  <td className="px-3.5 py-2 text-[#26384A]">{label}</td>
                                  <td
                                    className={cn(
                                      "px-3.5 py-2 text-right font-medium text-[#101C2B]",
                                      isTotal && (selectedFinRow.cm_after_fixed_inr < 0 ? "text-[#B34040]" : "text-[#216B53]")
                                    )}
                                  >
                                    {value}
                                  </td>
                                </tr>
                              );
                            })}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>

                  <div>
                    <SectionHeader
                      eyebrow="Refund Accounting Sensitivity"
                      title={`Scenarios A / B / C (${finQ.data.city_filter} · ${horizon} Nights)`}
                      subtitle="Scenario A = 0% refund reversal · B = 22% simplified goods-margin · C = 100% full stress."
                    />
                    <EChart option={scenarioChartOption} height={310} />
                  </div>
                </div>

                <div className="border border-[#DDD9CE] bg-[#F4F3EF]/50 p-4">
                  <div className="eyebrow text-[#5C6B7C] mb-2">Financial Interpretation Disclosures</div>
                  <ul className="space-y-1 text-[12px] text-[#26384A] list-disc pl-5">
                    {finQ.data.notes.map((n, i) => (
                      <li key={i}>{n}</li>
                    ))}
                  </ul>
                </div>
              </>
            )}
          </div>
        )}

        {/* ── TAB E: EVIDENCE & LIMITATIONS ────────────────────────────────── */}
        {tab === "evidence" && (
          <div className="p-5 space-y-6">
            <SectionHeader
              eyebrow="Governance, Lineage & Limitations"
              title="Phase 8A Reproducibility & Statistical Disclosure"
              subtitle="Complete audit trail tying predictive outputs back to validated DuckDB warehouse tables."
            />
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div className="border border-[#DDD9CE] p-4 space-y-2 text-[12.5px]">
                <div className="eyebrow text-[#825D1F]">Dataset & Chronological Split</div>
                <div className="flex justify-between">
                  <span className="text-[#5C6B7C]">Source Table</span>
                  <code className="text-[#101C2B] font-mono text-[11.5px]">store_night_profitability</code>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#5C6B7C]">Historical Panel</span>
                  <span className="tabular-nums font-medium">{ov.historical_rows} rows ({ov.historical_stores} × {ov.historical_nights})</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#5C6B7C]">Historical Delivered Orders</span>
                  <span className="tabular-nums font-medium">{formatCount(ov.historical_total_orders)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#5C6B7C]">Validation Split</span>
                  <span className="tabular-nums">{ov.split_metadata.validation_window}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#5C6B7C]">Holdout Split (unseen)</span>
                  <span className="tabular-nums">{ov.split_metadata.holdout_window}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#5C6B7C]">Forecast Origin / Seed</span>
                  <span className="tabular-nums font-mono text-[11.5px]">{ov.data_origin} / {ov.random_seed}</span>
                </div>
              </div>

              <div className="border border-[#DDD9CE] p-4 space-y-2 text-[12.5px]">
                <div className="eyebrow text-[#825D1F]">Uncertainty & Coverage Check</div>
                <p className="text-[#26384A] leading-relaxed">{ov.split_metadata.interval_method}</p>
                <div className="flex justify-between pt-2 border-t border-[#ECE9E1]">
                  <span className="text-[#5C6B7C]">Holdout 7d Coverage (Nominal 80%)</span>
                  <span className="tabular-nums font-semibold">{formatPct(ov.holdout_coverage_80_pct, 2)}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-[#5C6B7C]">Holdout 7d Coverage (Nominal 95%)</span>
                  <span className="tabular-nums font-semibold">{formatPct(ov.holdout_coverage_95_pct, 2)}</span>
                </div>
                <div className="pt-2 border-t border-[#ECE9E1] flex flex-wrap gap-2">
                  <a
                    href={api.forecastExportCsvUrl(7)}
                    className="inline-flex items-center gap-1 border border-[#DDD9CE] px-2.5 py-1 text-[11px] font-medium text-[#101C2B] hover:bg-[#F4F3EF]"
                  >
                    <Download className="h-3 w-3" /> 7d Store Forecast CSV
                  </a>
                  <a
                    href={api.forecastExportCsvUrl(14)}
                    className="inline-flex items-center gap-1 border border-[#DDD9CE] px-2.5 py-1 text-[11px] font-medium text-[#101C2B] hover:bg-[#F4F3EF]"
                  >
                    <Download className="h-3 w-3" /> 14d Store Forecast CSV
                  </a>
                  <a
                    href={api.forecastBacktestingCsvUrl}
                    className="inline-flex items-center gap-1 border border-[#DDD9CE] px-2.5 py-1 text-[11px] font-medium text-[#101C2B] hover:bg-[#F4F3EF]"
                  >
                    <Download className="h-3 w-3" /> Model Comparison CSV
                  </a>
                </div>
              </div>
            </div>

            <div className="border border-[#DDD9CE] bg-[#F4F3EF]/50 p-4">
              <div className="eyebrow text-[#5C6B7C] mb-2">Key Analytical Limitations</div>
              <ul className="space-y-1.5 text-[12.5px] text-[#26384A] list-disc pl-5">
                {ov.limitations.map((l, idx) => (
                  <li key={idx}>{l}</li>
                ))}
              </ul>
            </div>
          </div>
        )}
      </Sheet>
    </div>
  );
}
export default ForecastingPage;
