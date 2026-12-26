import { useMemo } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, ArrowUpRight, Presentation } from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import { buildDecisionQueue } from "../services/decisionQueue";
import {
  formatCount,
  formatDecimal,
  formatInr,
  formatInrCompact,
  formatPct,
  cn,
} from "../services/format";
import { Badge, EmptyState, ErrorState, MetricStripItem, PageLoading, SectionHeader, Sheet } from "../components/ui";
import { EChart } from "../components/EChart";

export function OverviewPage() {
  const { filters, openEvidence, setPresentationOpen } = useApp();
  const navigate = useNavigate();

  const q = useQuery({
    queryKey: ["overview", filters.startDate, filters.endDate, filters.cities.join(","), filters.scenario, filters.experimentGroup],
    queryFn: () => api.overview(filters),
  });
  const mktQ = useQuery({
    queryKey: ["markets", filters.startDate, filters.endDate, filters.cities.join(","), "", filters.scenario, filters.experimentGroup],
    queryFn: () => api.markets(filters),
  });
  const finQ = useQuery({
    queryKey: ["financials", filters.startDate, filters.endDate, filters.cities.join(","), "", "night", filters.scenario, filters.experimentGroup],
    queryFn: () => api.financials(filters, "night"),
  });
  const expQ = useQuery({
    queryKey: ["experiment"],
    queryFn: api.experiment,
    staleTime: 30 * 60 * 1000,
  });

  const kpis = q.data?.kpis;

  const decisionQueue = useMemo(
    () =>
      buildDecisionQueue({
        overview: q.data,
        markets: mktQ.data,
        experiment: expQ.data,
        financials: finQ.data,
      }),
    [q.data, mktQ.data, expQ.data, finQ.data]
  );

  const waterfallOption = useMemo(() => {
    const steps = q.data?.night_waterfall ?? [];
    if (!steps.length) return {};
    let running = 0;
    const baseData: number[] = [];
    const barData: { value: number; itemStyle: { color: string }; rawVal: number; label: { position: "top" | "bottom" } }[] = [];
    steps.forEach((s) => {
      if (s.type === "start" || s.type === "subtotal" || s.type === "total") {
        const val = s.value;
        baseData.push(0);
        barData.push({
          value: val,
          rawVal: val,
          itemStyle: {
            color: s.type === "total" ? (val >= 0 ? "#216B53" : "#B34040") : "#101C2B",
          },
          label: { position: val >= 0 ? "top" : "bottom" },
        });
        running = val;
      } else {
        const next = running + s.value;
        baseData.push(s.value >= 0 ? running : next);
        barData.push({
          value: Math.abs(s.value),
          rawVal: s.value,
          itemStyle: { color: s.value >= 0 ? "#216B53" : "#B34040" },
          label: { position: "top" },
        });
        running = next;
      }
    });
    return {
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        formatter: (params: { dataIndex: number; name: string }[]) => {
          const p = params[0];
          const raw = barData[p.dataIndex]?.rawVal ?? 0;
          return `<div style="font-size:12px"><b>${p.name}</b><br/>${formatInr(raw, 2, true)}</div>`;
        },
      },
      grid: { left: 68, right: 16, top: 28, bottom: 64 },
      xAxis: {
        type: "category",
        data: steps.map((s) => s.label),
        axisLabel: { fontSize: 10, color: "#26384A", interval: 0, width: 72, overflow: "break", lineHeight: 13 },
        axisLine: { lineStyle: { color: "#DDD9CE" } },
        axisTick: { show: false },
      },
      yAxis: {
        type: "value",
        axisLabel: { fontSize: 10.5, color: "#5C6B7C", formatter: (v: number) => formatInrCompact(v) },
        splitLine: { lineStyle: { color: "#ECEAE2" } },
      },
      series: [
        { name: "Base", type: "bar", stack: "wf", silent: true, itemStyle: { color: "transparent" }, data: baseData },
        {
          name: "Amount",
          type: "bar",
          stack: "wf",
          barMaxWidth: 42,
          data: barData,
          label: {
            show: true,
            fontSize: 10,
            color: "#26384A",
            formatter: (p: { dataIndex: number }) => formatInrCompact(barData[p.dataIndex]?.rawVal ?? 0),
          },
        },
      ],
    };
  }, [q.data]);

  const weeklyOption = useMemo(() => {
    const rows = q.data?.weekly_trend ?? [];
    const weeks = Array.from(new Set(rows.map((r) => r.week_number))).sort((a, b) => a - b);
    const labels = weeks.map((w) => {
      const sample = rows.find((r) => r.week_number === w);
      return sample ? `W${w}\n${sample.week_start.slice(5)}` : `W${w}`;
    });
    const dayMap = new Map<number, number>();
    const nightMap = new Map<number, number>();
    rows.forEach((r) => {
      if (r.day_night_band === "day") dayMap.set(r.week_number, (dayMap.get(r.week_number) ?? 0) + r.orders);
      if (r.day_night_band === "night") nightMap.set(r.week_number, (nightMap.get(r.week_number) ?? 0) + r.orders);
    });
    const launchIdx = weeks.findIndex((w) => {
      const s = rows.find((r) => r.week_number === w);
      return s && s.launch_period === "post_launch";
    });
    return {
      tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
      legend: { top: 0, right: 0, textStyle: { fontSize: 11, color: "#26384A" }, itemWidth: 10, itemHeight: 10 },
      grid: { left: 46, right: 14, top: 44, bottom: 42 },
      xAxis: {
        type: "category",
        data: labels,
        axisLabel: { fontSize: 10, color: "#5C6B7C", lineHeight: 12 },
        axisLine: { lineStyle: { color: "#DDD9CE" } },
        axisTick: { show: false },
      },
      yAxis: {
        type: "value",
        axisLabel: { fontSize: 10.5, color: "#5C6B7C", formatter: (v: number) => `${(v / 1000).toFixed(0)}k` },
        splitLine: { lineStyle: { color: "#ECEAE2" } },
      },
      series: [
        {
          name: "Day",
          type: "bar",
          stack: "total",
          data: weeks.map((w) => dayMap.get(w) ?? 0),
          itemStyle: { color: "#9AA5B1" },
          markLine:
            launchIdx >= 0
              ? {
                  symbol: ["none", "none"],
                  silent: true,
                  lineStyle: { color: "#946C29", type: "dashed", width: 1.5 },
                  label: {
                    show: true,
                    position: "end",
                    distance: 6,
                    formatter: "Launch Sep 28",
                    fontSize: 10,
                    color: "#73521A",
                    fontWeight: 600,
                    backgroundColor: "#F8F2E6",
                    borderColor: "#C7AD80",
                    borderWidth: 1,
                    padding: [2, 5],
                  },
                  data: [{ xAxis: launchIdx - 0.5 }],
                }
              : undefined,
        },
        {
          name: "Night",
          type: "bar",
          stack: "total",
          data: weeks.map((w) => nightMap.get(w) ?? 0),
          itemStyle: { color: "#101C2B" },
        },
      ],
    };
  }, [q.data]);

  const matrixOption = useMemo(() => {
    const cities = q.data?.city_comparison ?? [];
    if (!cities.length) return {};
    const maxOrders = Math.max(...cities.map((c) => c.night_orders), 1);
    return {
      tooltip: {
        formatter: (p: { data: { city: string; x: number; y: number; orders: number; total: number } }) => {
          const d = p.data;
          return `<div style="font-size:12px"><b>${d.city}</b><br/>Density: ${formatDecimal(d.x)} orders/night<br/>CM/order: ${formatInr(d.y, 2, true)}<br/>Total CM: ${formatInrCompact(d.total, true)}<br/>Volume: ${formatCount(d.orders)} orders</div>`;
        },
      },
      grid: { left: 52, right: 24, top: 28, bottom: 44 },
      xAxis: {
        type: "value",
        name: "Orders / Store-Night",
        nameLocation: "middle",
        nameGap: 26,
        nameTextStyle: { fontSize: 10.5, color: "#5C6B7C" },
        min: 18,
        max: 49,
        axisLabel: { fontSize: 10.5, color: "#5C6B7C" },
        splitLine: { lineStyle: { color: "#ECEAE2" } },
      },
      yAxis: {
        type: "value",
        name: "CM / Ord (₹)",
        nameTextStyle: { fontSize: 10.5, color: "#5C6B7C" },
        min: -66,
        max: 14,
        axisLabel: { fontSize: 10.5, color: "#5C6B7C", formatter: (v: number) => `₹${v}` },
        splitLine: { lineStyle: { color: "#ECEAE2" } },
      },
      series: [
        {
          type: "scatter",
          data: cities.map((c) => {
            const labelPos: Record<string, "left" | "right" | "top" | "bottom"> = {
              Hyderabad: "bottom",
              Gurugram: "top",
              Mumbai: "bottom",
              Bengaluru: "bottom",
            };
            return {
              value: [c.orders_per_store_night ?? 0, c.night_cm_per_order ?? 0],
              city: c.city,
              x: c.orders_per_store_night ?? 0,
              y: c.night_cm_per_order ?? 0,
              orders: c.night_orders,
              total: c.night_cm_after_store,
              symbolSize: Math.max(20, Math.sqrt(c.night_orders / maxOrders) * 38),
              label: {
                show: true,
                position: labelPos[c.city] ?? "top",
                distance: 6,
                fontSize: 10,
                fontWeight: 600,
                color: "#101C2B",
                formatter: c.city,
              },
              itemStyle: {
                color: (c.night_cm_per_order ?? 0) >= 0 ? "rgba(33,107,83,0.82)" : "rgba(179,64,64,0.8)",
                borderColor: "#101C2B",
                borderWidth: 1,
              },
            };
          }),
          markLine: {
            silent: true,
            symbol: ["none", "none"],
            lineStyle: { color: "#946C29", type: "dashed", width: 1 },
            label: { formatter: "₹0 BE", position: "insideStartTop", fontSize: 9.5, color: "#73521A" },
            data: [{ yAxis: 0 }],
          },
        },
      ],
    };
  }, [q.data]);

  if (q.isLoading) return <PageLoading />;
  if (q.isError) return <ErrorState message={(q.error as Error).message} />;
  if (!kpis || kpis.selected_orders === 0) {
    return (
      <EmptyState
        title="No delivered orders in the selected analytical scope"
        description="Widen the date range or clear the market filter to inspect night delivery viability."
      />
    );
  }

  const nightProfitable = kpis.night_cm_after_store >= 0;
  const actualDensity = kpis.orders_per_store_night ?? 0;
  const contBE = kpis.break_even_orders_continuous;
  const bePct = contBE && contBE > 0 ? Math.min(100, (actualDensity / contBE) * 100) : 0;
  const expVarRow = expQ.data?.hypothesis_tests.find((r) => r.metric === "post_night_cm_before_store_a");

  return (
    <div className="space-y-6 w-full min-w-0 max-w-full overflow-x-hidden">
      {/* Midnight Navy Executive Assessment Masthead */}
      <section className="bg-[#101C2B] text-white border border-[#101C2B] border-t-2 border-t-[#C7AD80] overflow-hidden w-full max-w-full">
        <div className="grid grid-cols-1 lg:grid-cols-12 min-w-0">
          {/* Left Narrative */}
          <div className="lg:col-span-7 min-w-0 p-4 sm:p-8 flex flex-col justify-between gap-5 sm:gap-6 border-b lg:border-b-0 lg:border-r border-white/12">
            <div className="min-w-0">
              <div className="flex flex-wrap items-center gap-2 mb-3">
                <span className="eyebrow text-[#C7AD80]">
                  Executive Assessment · Scenario {filters.scenario}
                </span>
                <span className="text-white/30">•</span>
                <span className="text-[11px] font-mono text-[#B6C4D4] tabular-nums">
                  {filters.startDate} → {filters.endDate}
                </span>
              </div>
              <h2 className="text-[22px] sm:text-[32px] font-semibold tracking-[-0.02em] leading-[1.18] text-white max-w-xl break-words">
                {nightProfitable
                  ? "Night demand established. Contribution margin is positive."
                  : "Demand established. Financial viability remains unproven."}
              </h2>
              <p className="mt-3 text-[13.5px] text-[#CBD5E1] leading-relaxed max-w-2xl">
                Late-night orders contribute{" "}
                <strong className="text-white tabular-nums">
                  {formatInr(kpis.night_cm_before_per_order, 2, true)}
                </strong>{" "}
                per order before fixed store costs, yet post a{" "}
                <strong className={nightProfitable ? "text-[#7ED0B0]" : "text-[#EE9B9B]"}>
                  {formatInr(kpis.night_cm_after_store, 2, true)}
                </strong>{" "}
                total contribution result once{" "}
                <span className="tabular-nums text-white">{formatInr(kpis.night_fixed_store_costs, 0)}</span>{" "}
                of fixed dark-store costs ({formatCount(kpis.night_store_nights)} store-nights) are included.
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-3 pt-2">
              <Link
                to="/simulator"
                className="inline-flex items-center gap-1.5 bg-[#C7AD80] px-3.5 py-2 text-[12px] font-semibold text-[#101C2B] hover:bg-[#DFD0B4] transition-colors"
              >
                Model Break-Even Policies
                <ArrowRight className="h-3.5 w-3.5" />
              </Link>
              <button
                type="button"
                onClick={() => setPresentationOpen(true)}
                className="inline-flex items-center gap-1.5 border border-white/25 px-3.5 py-2 text-[12px] font-medium text-[#F4F3EF] hover:border-[#C7AD80] hover:text-[#DFD0B4] transition-colors"
              >
                <Presentation className="h-3.5 w-3.5" />
                Guided Briefing
              </button>
              <Link
                to="/priorities"
                className="text-[12px] text-[#DFD0B4] underline underline-offset-4 hover:text-white ml-1"
              >
                View Priority Queue ({decisionQueue.length})
              </Link>
            </div>
          </div>

          {/* Right Editorial Metric Ledger */}
          <div className="lg:col-span-5 min-w-0 grid grid-cols-1 sm:grid-cols-2 divide-y sm:divide-x divide-white/10">
            <div className="p-5">
              <MetricStripItem
                dark
                label="Contribution Deficit"
                value={formatInrCompact(kpis.night_cm_after_store, true)}
                tone={nightProfitable ? "positive" : "negative"}
                subtext={`${formatInr(kpis.night_cm_per_order, 2, true)} / night order`}
                onEvidence={() => openEvidence("night_cm_after_fixed")}
              />
            </div>
            <div className="p-5">
              <MetricStripItem
                dark
                label="Night Demand"
                value={formatCount(kpis.night_orders)}
                subtext={`${formatPct(kpis.night_order_share_pct)} of ${formatCount(kpis.selected_orders)} orders`}
                onEvidence={() => openEvidence("night_delivered_orders")}
              />
            </div>
            <div className="p-5">
              <MetricStripItem
                dark
                label="Operating Density"
                value={formatDecimal(kpis.orders_per_store_night)}
                tone={contBE !== null && actualDensity >= contBE ? "positive" : "warning"}
                subtext={
                  contBE !== null
                    ? `BE: ${formatDecimal(contBE)} cont. / ${kpis.break_even_orders_rounded} target`
                    : "Break-even unattainable"
                }
                onEvidence={() => openEvidence("orders_per_store_night")}
              />
            </div>
            <div className="p-5">
              <MetricStripItem
                dark
                label="Free-Delivery Δ / User"
                value={expVarRow ? formatInr(expVarRow.abs_diff, 2, true) : "—"}
                tone="negative"
                subtext="Fixed 42k ITT · Pre-store basis"
                onEvidence={() => openEvidence("exp_variable_cm_diff")}
              />
            </div>
          </div>
        </div>
      </section>

      {/* Compact Secondary Reference Strip (fine horizontal ledger) */}
      <div className="border-y border-[#DDD9CE] bg-white px-5 py-3 grid grid-cols-2 lg:grid-cols-4 gap-4 divide-y lg:divide-y-0 lg:divide-x divide-[#E9E6DE]">
        <div className="pt-1 lg:pt-0 lg:pr-4">
          <div className="text-[10.5px] font-semibold uppercase tracking-[0.08em] text-[#5C6B7C]">Net GMV (Scope)</div>
          <div className="text-[16px] font-semibold tabular-nums text-[#101C2B] mt-0.5 flex items-baseline gap-2">
            {formatInrCompact(kpis.post_launch_net_gmv)}
            <button type="button" onClick={() => openEvidence("post_launch_net_gmv")} className="text-[10.5px] font-normal text-[#825D1F] hover:underline">
              Evidence
            </button>
          </div>
        </div>
        <div className="pt-2 lg:pt-0 lg:px-4">
          <div className="text-[10.5px] font-semibold uppercase tracking-[0.08em] text-[#5C6B7C]">Pre-Store CM Coverage</div>
          <div className="text-[16px] font-semibold tabular-nums text-[#101C2B] mt-0.5">
            {formatPct(kpis.night_positive_var_cm_pct)}{" "}
            <span className="text-[11px] font-normal text-[#5C6B7C]">positive orders</span>
          </div>
        </div>
        <div className="pt-2 lg:pt-0 lg:px-4">
          <div className="text-[10.5px] font-semibold uppercase tracking-[0.08em] text-[#5C6B7C]">Window Repeat Ordering</div>
          <div className="text-[16px] font-semibold tabular-nums text-[#101C2B] mt-0.5">
            {formatPct(kpis.night_repeat_rate_pct)}{" "}
            <span className="text-[11px] font-normal text-[#5C6B7C]">({formatCount(kpis.night_customers_2plus)}/{formatCount(kpis.night_customers_1plus)})</span>
          </div>
        </div>
        <div className="pt-2 lg:pt-0 lg:pl-4">
          <div className="text-[10.5px] font-semibold uppercase tracking-[0.08em] text-[#5C6B7C]">16-Week Cleaned Total</div>
          <div className="text-[16px] font-semibold tabular-nums text-[#101C2B] mt-0.5">
            {formatCount(kpis.delivered_orders_16wk)}{" "}
            <span className="text-[11px] font-normal text-[#5C6B7C]">delivered orders</span>
          </div>
        </div>
      </div>

      {/* Asymmetrical Row 1: Waterfall + Demand Evolution */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <Sheet className="xl:col-span-7">
          <SectionHeader
            eyebrow="Financial Bridge"
            title="Night Revenue-to-Contribution Waterfall"
            subtitle={`Scenario ${filters.scenario} · Fixed dark-store cost ₹2,300/store-night · Not company-wide net profit`}
            action={
              <Link to="/financials" className="text-[11.5px] font-semibold text-[#101C2B] hover:text-[#825D1F] inline-flex items-center gap-1">
                Statement <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            }
          />
          <EChart option={waterfallOption} height={290} />
        </Sheet>

        <Sheet className="xl:col-span-5">
          <SectionHeader
            eyebrow="Demand Evolution"
            title="16-Week Order Volume (Day vs. Night)"
            subtitle="Includes pre-launch baseline and launch marker"
          />
          <EChart option={weeklyOption} height={290} />
        </Sheet>
      </div>

      {/* Asymmetrical Row 2: Strategic Decision Queue + Regional Viability Matrix */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <Sheet className="xl:col-span-7">
          <SectionHeader
            eyebrow="Management Agenda"
            title="Strategic Decision Queue"
            subtitle="Generated dynamically from validated API evidence using documented priority rules"
            action={
              <Link to="/priorities" className="text-[11.5px] font-semibold text-[#101C2B] hover:text-[#825D1F] inline-flex items-center gap-1">
                Full Queue <ArrowUpRight className="h-3.5 w-3.5" />
              </Link>
            }
          />
          <div className="divide-y divide-[#E9E6DE]">
            {decisionQueue.slice(0, 4).map((item) => (
              <div key={item.id} className="py-3.5 first:pt-1 last:pb-1 flex flex-col sm:flex-row sm:items-start justify-between gap-3">
                <div className="min-w-0 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-[10.5px] text-[#5C6B7C]">{item.id}</span>
                    <Badge
                      tone={
                        item.priority === "Critical"
                          ? "negative"
                          : item.priority === "High"
                            ? "warning"
                            : "neutral"
                      }
                    >
                      {item.priority}
                    </Badge>
                    <h3 className="text-[13px] font-semibold text-[#101C2B]">{item.title}</h3>
                  </div>
                  <div className="text-[12px] font-medium text-[#26384A] tabular-nums">{item.exposure}</div>
                  <p className="text-[11.5px] text-[#5C6B7C] leading-snug">{item.proposedAction}</p>
                </div>
                <Link
                  to={item.targetPath}
                  className="shrink-0 self-start text-[11.5px] font-semibold text-[#101C2B] border border-[#DDD9CE] px-2.5 py-1 hover:border-[#101C2B] hover:bg-[#F4F3EF] transition-colors inline-flex items-center gap-1"
                >
                  Inspect <ArrowRight className="h-3 w-3" />
                </Link>
              </div>
            ))}
          </div>
        </Sheet>

        <Sheet className="xl:col-span-5 flex flex-col justify-between">
          <div>
            <SectionHeader
              eyebrow="Regional Spread"
              title="Regional Viability Matrix"
              subtitle="Click a city to inspect store-level intelligence"
              action={
                <Link to="/markets" className="text-[11.5px] font-semibold text-[#101C2B] hover:text-[#825D1F] inline-flex items-center gap-1">
                  Matrix <ArrowUpRight className="h-3.5 w-3.5" />
                </Link>
              }
            />
            <EChart
              option={matrixOption}
              height={235}
              onClick={() => navigate("/markets")}
            />
          </div>

          <div className="mt-4 pt-3.5 border-t border-[#E9E6DE]">
            <div className="flex justify-between text-[11.5px] mb-1.5">
              <span className="font-semibold text-[#101C2B]">Break-Even Density Progress</span>
              <span className="tabular-nums text-[#5C6B7C]">
                {formatDecimal(actualDensity)} / {contBE !== null ? `${formatDecimal(contBE)} cont.` : "N/A"}
              </span>
            </div>
            <div className="h-2 w-full bg-[#ECEAE2] overflow-hidden">
              <div
                className={cn("h-full transition-all", nightProfitable ? "bg-[#216B53]" : "bg-[#B34040]")}
                style={{ width: `${bePct}%` }}
              />
            </div>
            {contBE !== null && (
              <div className="mt-1.5 text-[11px] text-[#5C6B7C] tabular-nums">
                Gap: {formatDecimal(Math.max(0, contBE - actualDensity))} orders/store-night · Rounded operational target: {kpis.break_even_orders_rounded} orders
              </div>
            )}
          </div>
        </Sheet>
      </div>
    </div>
  );
}
