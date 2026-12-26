import { Fragment, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { ChevronDown, ChevronRight, Info } from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import { formatCount, formatDecimal, formatInr, formatInrCompact, formatPct, cn } from "../services/format";
import { Badge, EmptyState, ErrorState, PageLoading, SectionHeader, Sheet } from "../components/ui";
import { EChart } from "../components/EChart";
import type { DayNightBand } from "../types/api";

type TabKey = "statement" | "hourly" | "refunds" | "breakeven";

interface StmtGroup {
  id: string;
  label: string;
  nightVal: number;
  dayVal: number;
  nightPerOrd: number | null;
  dayPerOrd: number | null;
  bold?: boolean;
  toneBySign?: boolean;
  children?: {
    label: string;
    nightVal: number;
    dayVal: number;
    nightPerOrd: number | null;
    dayPerOrd: number | null;
  }[];
}

export function FinancialPerformancePage() {
  const { filters, openEvidence } = useApp();
  const [tab, setTab] = useState<TabKey>("statement");
  const [band, setBand] = useState<DayNightBand>("night");
  const [expanded, setExpanded] = useState<Record<string, boolean>>({
    gmv: true,
    revenue: true,
    variable: true,
    fixed: false,
  });

  const q = useQuery({
    queryKey: [
      "financials",
      filters.startDate,
      filters.endDate,
      filters.cities.join(","),
      filters.stores.join(","),
      band,
      filters.scenario,
      filters.experimentGroup,
    ],
    queryFn: () => api.financials(filters, band),
  });

  const waterfallOption = useMemo(() => {
    if (!q.data) return {};
    const s = q.data.selected;
    const steps = [
      { label: "Net Rev (A)", val: s.net_revenue_a, start: true },
      ...(s.refund_deduction > 0 ? [{ label: `Refunds (${filters.scenario})`, val: -s.refund_deduction }] : []),
      { label: "Rider Costs", val: -s.rider_costs },
      { label: "Packaging", val: -s.packaging_costs },
      { label: "Fixed Store", val: -s.fixed_store_costs },
      { label: "Contribution", val: s.cm_after_store, total: true },
    ];
    let run = 0;
    const base: number[] = [];
    const bars: { value: number; raw: number; itemStyle: { color: string }; label: { position: "top" | "bottom" } }[] = [];
    steps.forEach((st) => {
      if (st.start || st.total) {
        base.push(0);
        bars.push({
          value: st.val,
          raw: st.val,
          itemStyle: { color: st.total ? (st.val >= 0 ? "#216B53" : "#B34040") : "#101C2B" },
          label: { position: st.val >= 0 ? "top" : "bottom" },
        });
        run = st.val;
      } else {
        const next = run + st.val;
        base.push(st.val >= 0 ? run : next);
        bars.push({
          value: Math.abs(st.val),
          raw: st.val,
          itemStyle: { color: st.val >= 0 ? "#216B53" : "#B34040" },
          label: { position: "top" },
        });
        run = next;
      }
    });
    return {
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        formatter: (p: { dataIndex: number; name: string }[]) =>
          `<div style="font-size:12px"><b>${p[0].name}</b><br/>${formatInr(bars[p[0].dataIndex].raw, 2, true)}</div>`,
      },
      grid: { left: 68, right: 16, top: 28, bottom: 52 },
      xAxis: { type: "category", data: steps.map((st) => st.label), axisLabel: { fontSize: 10.5, color: "#26384A", interval: 0 }, axisLine: { lineStyle: { color: "#DDD9CE" } }, axisTick: { show: false } },
      yAxis: { type: "value", axisLabel: { fontSize: 10.5, color: "#5C6B7C", formatter: (v: number) => formatInrCompact(v) }, splitLine: { lineStyle: { color: "#ECEAE2" } } },
      series: [
        { type: "bar", stack: "s", silent: true, itemStyle: { color: "transparent" }, data: base },
        {
          type: "bar",
          stack: "s",
          barMaxWidth: 46,
          data: bars,
          label: {
            show: true,
            fontSize: 10,
            color: "#26384A",
            formatter: (p: { dataIndex: number }) => formatInrCompact(bars[p.dataIndex]?.raw ?? 0),
          },
        },
      ],
    };
  }, [q.data, filters.scenario]);

  const hourlyOption = useMemo(() => {
    const rows = q.data?.hourly ?? [];
    return {
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        formatter: (params: { dataIndex: number }[]) => {
          const r = rows[params[0].dataIndex];
          return `<div style="font-size:12px"><b>${String(r.order_hour).padStart(2, "0")}:00 IST (${r.day_night_band})</b><br/>Orders: ${formatCount(r.orders)}<br/>CM / Order: ${formatInr(r.cm_per_order, 2, true)}<br/>Rider Cost: ${formatInr(r.rider_cost_per_order, 2)}<br/>Total CM: ${formatInr(r.cm_after_store, 2, true)}</div>`;
        },
      },
      grid: { left: 56, right: 16, top: 24, bottom: 38 },
      xAxis: { type: "category", data: rows.map((r) => `${String(r.order_hour).padStart(2, "0")}h`), axisLabel: { fontSize: 10.5, color: "#5C6B7C" }, axisLine: { lineStyle: { color: "#DDD9CE" } }, axisTick: { show: false } },
      yAxis: { type: "value", name: "₹ / Ord", nameTextStyle: { fontSize: 10.5, color: "#5C6B7C" }, axisLabel: { fontSize: 10.5, color: "#5C6B7C", formatter: (v: number) => `₹${v}` }, splitLine: { lineStyle: { color: "#ECEAE2" } } },
      series: [
        {
          type: "bar",
          data: rows.map((r) => ({
            value: r.cm_per_order ?? 0,
            itemStyle: { color: (r.cm_per_order ?? 0) >= 0 ? "#216B53" : "#B34040" },
          })),
        },
      ],
    };
  }, [q.data]);

  if (q.isLoading) return <PageLoading />;
  if (q.isError) return <ErrorState message={(q.error as Error).message} />;
  if (!q.data || (q.data.night.orders === 0 && q.data.day.orders === 0)) {
    return (
      <EmptyState
        title="No financial records for the current analytical scope"
        description="Widen the date range or clear market filters to inspect contribution statements."
      />
    );
  }

  const { selected, night, day, refund_sensitivity, break_even } = q.data;
  const perOrd = (val: number, ord: number) => (ord > 0 ? val / ord : null);

  const statementGroups: StmtGroup[] = [
    {
      id: "gmv",
      label: "Net Merchandise Value (Net GMV)",
      nightVal: night.net_gmv,
      dayVal: day.net_gmv,
      nightPerOrd: perOrd(night.net_gmv, night.orders),
      dayPerOrd: perOrd(day.net_gmv, day.orders),
      bold: true,
      children: [
        { label: "Gross GMV (Delivered)", nightVal: night.gross_gmv, dayVal: day.gross_gmv, nightPerOrd: night.aov_gross_gmv, dayPerOrd: day.aov_gross_gmv },
        { label: "Less: Linked Refunds", nightVal: -night.refund_amount, dayVal: -day.refund_amount, nightPerOrd: perOrd(-night.refund_amount, night.orders), dayPerOrd: perOrd(-day.refund_amount, day.orders) },
        { label: "Memo: Promotional Discounts", nightVal: night.discounts, dayVal: day.discounts, nightPerOrd: perOrd(night.discounts, night.orders), dayPerOrd: perOrd(day.discounts, day.orders) },
      ],
    },
    {
      id: "revenue",
      label: `Adjusted Net Revenue (Scenario ${filters.scenario})`,
      nightVal: night.net_revenue,
      dayVal: day.net_revenue,
      nightPerOrd: perOrd(night.net_revenue, night.orders),
      dayPerOrd: perOrd(day.net_revenue, day.orders),
      bold: true,
      children: [
        { label: "22% Margin on (Gross GMV − Discount)", nightVal: night.net_revenue_a - night.delivery_fees, dayVal: day.net_revenue_a - day.delivery_fees, nightPerOrd: perOrd(night.net_revenue_a - night.delivery_fees, night.orders), dayPerOrd: perOrd(day.net_revenue_a - day.delivery_fees, day.orders) },
        { label: "Delivery Fee Revenue", nightVal: night.delivery_fees, dayVal: day.delivery_fees, nightPerOrd: perOrd(night.delivery_fees, night.orders), dayPerOrd: perOrd(day.delivery_fees, day.orders) },
        { label: `Less: Refund Deduction (${filters.scenario})`, nightVal: -night.refund_deduction, dayVal: -day.refund_deduction, nightPerOrd: perOrd(-night.refund_deduction, night.orders), dayPerOrd: perOrd(-day.refund_deduction, day.orders) },
      ],
    },
    {
      id: "variable",
      label: "Total Variable Fulfillment Costs",
      nightVal: -night.variable_costs,
      dayVal: -day.variable_costs,
      nightPerOrd: perOrd(-night.variable_costs, night.orders),
      dayPerOrd: perOrd(-day.variable_costs, day.orders),
      children: [
        { label: "Rider Payouts (Hourly Table)", nightVal: -night.rider_costs, dayVal: -day.rider_costs, nightPerOrd: perOrd(-night.rider_costs, night.orders), dayPerOrd: perOrd(-day.rider_costs, day.orders) },
        { label: "Packaging Cost (₹7 / order)", nightVal: -night.packaging_costs, dayVal: -day.packaging_costs, nightPerOrd: perOrd(-night.packaging_costs, night.orders), dayPerOrd: perOrd(-day.packaging_costs, day.orders) },
      ],
    },
    {
      id: "cm_pre",
      label: "Contribution Before Fixed Store Costs",
      nightVal: night.cm_before_store,
      dayVal: day.cm_before_store,
      nightPerOrd: night.cm_before_per_order,
      dayPerOrd: day.cm_before_per_order,
      bold: true,
      toneBySign: true,
    },
    {
      id: "fixed",
      label: "Fixed Night Dark-Store Operating Costs",
      nightVal: -night.fixed_store_costs,
      dayVal: -day.fixed_store_costs,
      nightPerOrd: perOrd(-night.fixed_store_costs, night.orders),
      dayPerOrd: perOrd(-day.fixed_store_costs, day.orders),
      children: [
        { label: `₹2,300 × ${formatCount(night.store_nights)} eligible store-nights (${night.zero_order_nights} zero-order)`, nightVal: -night.fixed_store_costs, dayVal: 0, nightPerOrd: perOrd(-night.fixed_store_costs, night.orders), dayPerOrd: null },
      ],
    },
    {
      id: "cm_after",
      label: "Contribution After Fixed Store Costs",
      nightVal: night.cm_after_store,
      dayVal: day.cm_after_store,
      nightPerOrd: night.cm_after_per_order,
      dayPerOrd: day.cm_after_per_order,
      bold: true,
      toneBySign: true,
    },
  ];

  const tabs: { key: TabKey; label: string }[] = [
    { key: "statement", label: "Comparative Statement" },
    { key: "hourly", label: "Hourly Economics" },
    { key: "refunds", label: "Refund Sensitivity" },
    { key: "breakeven", label: "Break-Even Schedule" },
  ];

  return (
    <div className="space-y-6">
      {/* Executive Summary Band */}
      <div className="grid grid-cols-2 lg:grid-cols-4 border border-[#DDD9CE] bg-white divide-y lg:divide-y-0 lg:divide-x divide-[#E9E6DE]">
        <div className="p-4">
          <div className="eyebrow text-[#5C6B7C]">Net Revenue ({band})</div>
          <div className="mt-1.5 text-[21px] font-semibold tabular-nums text-[#101C2B]">{formatInrCompact(selected.net_revenue)}</div>
          <div className="text-[11px] text-[#5C6B7C] tabular-nums">{formatCount(selected.orders)} orders · AOV {formatInr(selected.aov_gross_gmv, 2)}</div>
        </div>
        <div className="p-4">
          <div className="eyebrow text-[#5C6B7C]">Pre-Store Contribution</div>
          <div className={cn("mt-1.5 text-[21px] font-semibold tabular-nums", selected.cm_before_store >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
            {formatInrCompact(selected.cm_before_store, true)}
          </div>
          <div className="text-[11px] text-[#5C6B7C] tabular-nums">{formatInr(selected.cm_before_per_order, 2, true)} / order</div>
        </div>
        <div className="p-4">
          <div className="flex items-center justify-between">
            <span className="eyebrow text-[#5C6B7C]">Post-Fixed Contribution</span>
            <button type="button" onClick={() => openEvidence("night_cm_after_fixed")} className="text-[10.5px] text-[#825D1F] hover:underline">
              Evidence
            </button>
          </div>
          <div className={cn("mt-1.5 text-[21px] font-semibold tabular-nums", selected.cm_after_store >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
            {formatInrCompact(selected.cm_after_store, true)}
          </div>
          <div className="text-[11px] text-[#5C6B7C] tabular-nums">{formatInr(selected.cm_after_per_order, 2, true)} / order</div>
        </div>
        <div className="p-4">
          <div className="eyebrow text-[#5C6B7C]">Contribution % Net Rev</div>
          <div className={cn("mt-1.5 text-[21px] font-semibold tabular-nums", (selected.cm_pct_net_rev ?? 0) >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
            {formatPct(selected.cm_pct_net_rev, 2, true)}
          </div>
          <div className="text-[11px] text-[#5C6B7C]">Fixed costs: {formatInrCompact(selected.fixed_store_costs)}</div>
        </div>
      </div>

      {/* Sub-navigation + Band Switcher */}
      <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[#DDD9CE]">
        <div className="flex flex-wrap">
          {tabs.map((t) => (
            <button
              key={t.key}
              type="button"
              onClick={() => setTab(t.key)}
              className={cn(
                "px-4 py-2.5 text-[12.5px] font-medium border-b-2 transition-colors",
                tab === t.key
                  ? "border-[#101C2B] text-[#101C2B]"
                  : "border-transparent text-[#5C6B7C] hover:text-[#101C2B]"
              )}
            >
              {t.label}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-1 pb-2 text-[11.5px]">
          <span className="text-[#5C6B7C] mr-1">Waterfall Band:</span>
          {(["night", "day", "all"] as DayNightBand[]).map((b) => (
            <button
              key={b}
              type="button"
              onClick={() => setBand(b)}
              className={cn(
                "px-2.5 py-1 border font-medium capitalize transition-colors",
                band === b
                  ? "bg-[#101C2B] border-[#101C2B] text-white"
                  : "bg-white border-[#DDD9CE] text-[#26384A] hover:bg-[#F4F3EF]"
              )}
            >
              {b === "all" ? "Combined" : b}
            </button>
          ))}
        </div>
      </div>

      {tab === "statement" && (
        <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
          {/* Expandable Comparative Financial Statement */}
          <Sheet className="xl:col-span-7 overflow-x-auto">
            <SectionHeader
              eyebrow="Comparative Ledger"
              title="Day vs. Night Contribution Statement"
              subtitle={`Click line-item groups to expand underlying revenue and cost components · Scenario ${filters.scenario}`}
            />
            <table className="w-full text-[12px] min-w-[580px]">
              <thead>
                <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase tracking-[0.06em] text-[#5C6B7C]">
                  <th className="py-2 pr-3 font-semibold">Line Item</th>
                  <th className="py-2 px-2 text-right font-semibold">Night Total</th>
                  <th className="py-2 px-2 text-right font-semibold">Night / Ord</th>
                  <th className="py-2 px-2 text-right font-semibold">Day Total</th>
                  <th className="py-2 pl-2 text-right font-semibold">Day / Ord</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#ECEAE2]">
                {statementGroups.map((g) => {
                  const hasKids = !!g.children?.length;
                  const isOpen = !!expanded[g.id];
                  return (
                    <Fragment key={g.id}>
                      <tr
                        className={cn(g.bold ? "bg-[#F8F7F3] font-semibold" : "", hasKids && "cursor-pointer hover:bg-[#F4F3EF]")}
                        onClick={() => hasKids && setExpanded((prev) => ({ ...prev, [g.id]: !prev[g.id] }))}
                      >
                        <td className="py-2.5 pr-3 text-[#101C2B]">
                          <div className="flex items-center gap-1.5">
                            {hasKids ? (
                              isOpen ? <ChevronDown className="h-3.5 w-3.5 text-[#5C6B7C]" /> : <ChevronRight className="h-3.5 w-3.5 text-[#5C6B7C]" />
                            ) : (
                              <span className="w-3.5" />
                            )}
                            <span>{g.label}</span>
                          </div>
                        </td>
                        <td className={cn("py-2.5 px-2 text-right tabular-nums", g.toneBySign && (g.nightVal >= 0 ? "text-[#216B53]" : "text-[#B34040]"))}>
                          {formatInr(g.nightVal, 0, g.nightVal < 0 || !!g.toneBySign)}
                        </td>
                        <td className={cn("py-2.5 px-2 text-right tabular-nums", g.toneBySign && ((g.nightPerOrd ?? 0) >= 0 ? "text-[#216B53]" : "text-[#B34040]"))}>
                          {formatInr(g.nightPerOrd, 2, true)}
                        </td>
                        <td className={cn("py-2.5 px-2 text-right tabular-nums text-[#26384A]", g.toneBySign && (g.dayVal >= 0 ? "text-[#216B53]" : "text-[#B34040]"))}>
                          {formatInr(g.dayVal, 0, g.dayVal < 0 || !!g.toneBySign)}
                        </td>
                        <td className="py-2.5 pl-2 text-right tabular-nums text-[#5C6B7C]">
                          {formatInr(g.dayPerOrd, 2, true)}
                        </td>
                      </tr>
                      {hasKids && isOpen && g.children!.map((kid) => (
                        <tr key={`${g.id}-${kid.label}`} className="text-[11.5px] text-[#5C6B7C]">
                          <td className="py-1.5 pr-3 pl-8">{kid.label}</td>
                          <td className="py-1.5 px-2 text-right tabular-nums">{formatInr(kid.nightVal, 0, kid.nightVal < 0)}</td>
                          <td className="py-1.5 px-2 text-right tabular-nums">{formatInr(kid.nightPerOrd, 2, true)}</td>
                          <td className="py-1.5 px-2 text-right tabular-nums">{formatInr(kid.dayVal, 0, kid.dayVal < 0)}</td>
                          <td className="py-1.5 pl-2 text-right tabular-nums">{kid.dayPerOrd !== null ? formatInr(kid.dayPerOrd, 2, true) : "—"}</td>
                        </tr>
                      ))}
                    </Fragment>
                  );
                })}
              </tbody>
            </table>
          </Sheet>

          <Sheet className="xl:col-span-5">
            <SectionHeader
              eyebrow="Interactive Bridge"
              title={`Contribution Waterfall (${band})`}
              subtitle="Exact contribution composition under current filters"
            />
            <EChart option={waterfallOption} height={310} />
          </Sheet>
        </div>
      )}

      {tab === "hourly" && (
        <Sheet>
          <SectionHeader
            eyebrow="Intraday Unit Economics"
            title="Hourly Contribution Margin per Order (00:00–23:59 IST)"
            subtitle="Night hours (00–03 IST) absorb allocated fixed dark-store costs and higher late-night rider payouts"
          />
          <EChart option={hourlyOption} height={360} />
        </Sheet>
      )}

      {tab === "refunds" && (
        <Sheet className="overflow-x-auto">
          <SectionHeader
            eyebrow="Accounting Sensitivity"
            title="Refund Treatment Scenarios (A / B / C)"
            subtitle="Scenario B (22% reversal) and C (100% stress test) are simplified sensitivity assumptions — not verified accounting rules"
          />
          <table className="w-full text-[12.5px] min-w-[660px]">
            <thead>
              <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase tracking-[0.06em] text-[#5C6B7C]">
                <th className="py-2 pr-3 font-semibold">Segment</th>
                <th className="py-2 px-3 font-semibold">Accounting Basis</th>
                <th className="py-2 px-3 text-right font-semibold">Net Revenue</th>
                <th className="py-2 px-3 text-right font-semibold">Total Contribution</th>
                <th className="py-2 px-3 text-right font-semibold">CM / Order</th>
                <th className="py-2 pl-3 text-right font-semibold">Viability</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#ECEAE2]">
              {refund_sensitivity.map((r, i) => (
                <tr key={`${r.segment}-${r.scenario}-${i}`}>
                  <td className="py-2.5 pr-3 font-semibold text-[#101C2B]">{r.segment}</td>
                  <td className="py-2.5 px-3 text-[#26384A]">{r.scenario}</td>
                  <td className="py-2.5 px-3 text-right tabular-nums">{formatInrCompact(r.net_revenue)}</td>
                  <td className={cn("py-2.5 px-3 text-right tabular-nums font-semibold", r.total_cm_after_store >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
                    {formatInr(r.total_cm_after_store, 2, true)}
                  </td>
                  <td className={cn("py-2.5 px-3 text-right tabular-nums font-semibold", r.cm_per_order_after_store >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
                    {formatInr(r.cm_per_order_after_store, 2, true)}
                  </td>
                  <td className="py-2.5 pl-3 text-right">
                    <Badge tone={r.is_profitable ? "positive" : "negative"}>
                      {r.is_profitable ? "Positive" : "Deficit"}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Sheet>
      )}

      {tab === "breakeven" && (
        <Sheet className="overflow-x-auto">
          <SectionHeader
            eyebrow="Feasibility Schedule"
            title="Break-Even Thresholds (Official Post-Launch Night Baseline)"
            subtitle="Separates continuous theoretical break-even from rounded integer operational targets (Scenario A)"
            action={
              <button type="button" onClick={() => openEvidence("break_even_orders")} className="text-[11.5px] font-semibold text-[#825D1F] hover:underline">
                View formula
              </button>
            }
          />
          <table className="w-full text-[12px] min-w-[780px]">
            <thead>
              <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase tracking-[0.06em] text-[#5C6B7C]">
                <th className="py-2 pr-3 font-semibold">Entity</th>
                <th className="py-2 px-2 font-semibold">Level</th>
                <th className="py-2 px-2 text-right font-semibold">Actual / Night</th>
                <th className="py-2 px-2 text-right font-semibold">Pre-Store CM / Ord</th>
                <th className="py-2 px-2 text-right font-semibold">Cont. BE</th>
                <th className="py-2 px-2 text-right font-semibold">Target (Ceil)</th>
                <th className="py-2 px-2 text-right font-semibold">Req. Lift (Cont. / Targ.)</th>
                <th className="py-2 pl-2 text-right font-semibold">BE Basket (₹)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#ECEAE2]">
              {break_even.map((b) => (
                <tr key={`${b.level_type}-${b.entity_id}`} className={b.level_type === "overall" ? "bg-[#F8F7F3] font-semibold" : ""}>
                  <td className="py-2 pr-3 text-[#101C2B]">{b.entity_id}</td>
                  <td className="py-2 px-2 text-[#5C6B7C] capitalize">{b.level_type}</td>
                  <td className="py-2 px-2 text-right tabular-nums">{formatDecimal(b.avg_orders_per_store_night)}</td>
                  <td className={cn("py-2 px-2 text-right tabular-nums", b.avg_cm_before_store_per_order_a >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
                    {formatInr(b.avg_cm_before_store_per_order_a, 2, true)}
                  </td>
                  <td className="py-2 px-2 text-right tabular-nums">
                    {b.break_even_orders_continuous !== null ? formatDecimal(b.break_even_orders_continuous) : "—"}
                  </td>
                  <td className="py-2 px-2 text-right tabular-nums">
                    {b.break_even_orders_per_store_night !== null ? b.break_even_orders_per_store_night : "Unattainable"}
                  </td>
                  <td className="py-2 px-2 text-right tabular-nums text-[#26384A]">
                    {b.pct_volume_increase_continuous !== null
                      ? `+${b.pct_volume_increase_continuous.toFixed(2)}% / +${(b.pct_volume_increase_rounded ?? 0).toFixed(2)}%`
                      : "—"}
                  </td>
                  <td className="py-2 pl-2 text-right tabular-nums">{formatInr(b.break_even_avg_basket_value_inr, 2)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Sheet>
      )}

      <div className="border-l-2 border-[#101C2B] bg-white px-4 py-3 text-[12px] text-[#26384A] flex items-start gap-2 border border-l-[#101C2B] border-[#DDD9CE]">
        <Info className="h-4 w-4 shrink-0 text-[#5C6B7C] mt-0.5" />
        <span>
          <strong>Accounting boundary:</strong> Contribution margin measures revenue minus rider, packaging, and fixed night dark-store costs only. Corporate overhead, marketing, technology, and taxes are excluded — do not label contribution as company-wide net profit.
        </span>
      </div>
    </div>
  );
}
