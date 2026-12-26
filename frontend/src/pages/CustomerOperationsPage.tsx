import { useMemo } from "react";
import { useQuery } from "@tanstack/react-query";
import { Info } from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import { formatCount, formatDecimal, formatPct } from "../services/format";
import { EmptyState, ErrorState, PageLoading, SectionHeader, Sheet } from "../components/ui";
import { EChart } from "../components/EChart";

export function CustomerOperationsPage() {
  const { filters, openEvidence } = useApp();

  const q = useQuery({
    queryKey: ["operations", filters.startDate, filters.endDate, filters.cities.join(","), filters.stores.join(","), filters.experimentGroup],
    queryFn: () => api.operations(filters),
  });

  const freqOption = useMemo(() => {
    const rows = q.data?.order_frequency ?? [];
    return {
      tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
      grid: { left: 52, right: 16, top: 18, bottom: 38 },
      xAxis: { type: "category", data: rows.map((r) => `${r.bucket} ord.`), axisLabel: { fontSize: 11, color: "#26384A" }, axisLine: { lineStyle: { color: "#DDD9CE" } }, axisTick: { show: false } },
      yAxis: { type: "value", axisLabel: { fontSize: 10.5, color: "#5C6B7C" }, splitLine: { lineStyle: { color: "#ECEAE2" } } },
      series: [{ type: "bar", barMaxWidth: 40, data: rows.map((r) => r.customers), itemStyle: { color: "#101C2B" } }],
    };
  }, [q.data]);

  const hourlyOption = useMemo(() => {
    const rows = q.data?.hourly_demand ?? [];
    return {
      tooltip: { trigger: "axis" },
      grid: { left: 52, right: 16, top: 18, bottom: 34 },
      xAxis: { type: "category", data: rows.map((r) => `${String(r.order_hour).padStart(2, "0")}h`), axisLabel: { fontSize: 10.5, color: "#5C6B7C" }, axisLine: { lineStyle: { color: "#DDD9CE" } }, axisTick: { show: false } },
      yAxis: { type: "value", axisLabel: { fontSize: 10.5, color: "#5C6B7C" }, splitLine: { lineStyle: { color: "#ECEAE2" } } },
      series: [
        {
          name: "Orders",
          type: "bar",
          data: rows.map((r) => ({
            value: r.orders,
            itemStyle: { color: r.day_night_band === "night" ? "#101C2B" : "#9AA5B1" },
          })),
        },
      ],
    };
  }, [q.data]);

  const slaOption = useMemo(() => {
    if (!q.data) return {};
    return {
      tooltip: { trigger: "axis", axisPointer: { type: "shadow" } },
      legend: { top: 0, right: 0, textStyle: { fontSize: 11, color: "#26384A" }, itemWidth: 10, itemHeight: 10 },
      grid: { left: 52, right: 16, top: 34, bottom: 34 },
      xAxis: { type: "category", data: ["Night (00–03:59)", "Day (04–23:59)"], axisLabel: { fontSize: 11.5, color: "#101C2B" }, axisLine: { lineStyle: { color: "#DDD9CE" } }, axisTick: { show: false } },
      yAxis: { type: "value", name: "Minutes", nameTextStyle: { fontSize: 10.5, color: "#5C6B7C" }, axisLabel: { fontSize: 10.5, color: "#5C6B7C" }, splitLine: { lineStyle: { color: "#ECEAE2" } } },
      series: [
        { name: "Promised SLA Target", type: "bar", barMaxWidth: 42, data: [q.data.night_ops.avg_promised_minutes ?? 0, q.data.day_ops.avg_promised_minutes ?? 0], itemStyle: { color: "#C7AD80" } },
        { name: "Actual Delivery Duration", type: "bar", barMaxWidth: 42, data: [q.data.night_ops.avg_delivered_minutes ?? 0, q.data.day_ops.avg_delivered_minutes ?? 0], itemStyle: { color: "#101C2B" } },
      ],
    };
  }, [q.data]);

  if (q.isLoading) return <PageLoading />;
  if (q.isError) return <ErrorState message={(q.error as Error).message} />;
  if (!q.data || q.data.night_ops.orders + q.data.day_ops.orders === 0) {
    return (
      <EmptyState
        title="No operational records match current filters"
        description="Widen the date range or clear market filters to inspect SLA, refunds, and repeat ordering."
      />
    );
  }

  const { customer_summary, night_ops, day_ops, city_ops } = q.data;

  return (
    <div className="space-y-6">
      {/* Compact Investigation Strip */}
      <div className="grid grid-cols-2 lg:grid-cols-4 border border-[#DDD9CE] bg-white divide-y lg:divide-y-0 lg:divide-x divide-[#E9E6DE]">
        <div className="p-4">
          <div className="flex items-center justify-between">
            <span className="eyebrow text-[#5C6B7C]">Window Repeat Rate</span>
            <button type="button" onClick={() => openEvidence("night_repeat_rate")} className="text-[10.5px] text-[#825D1F] hover:underline">Evidence</button>
          </div>
          <div className="mt-1.5 text-[21px] font-semibold tabular-nums text-[#101C2B]">{formatPct(customer_summary.repeat_rate_pct)}</div>
          <div className="text-[11px] text-[#5C6B7C] tabular-nums">{formatCount(customer_summary.repeat_customers)} / {formatCount(customer_summary.unique_night_customers)} buyers</div>
        </div>
        <div className="p-4">
          <div className="flex items-center justify-between">
            <span className="eyebrow text-[#5C6B7C]">Night SLA Attainment</span>
            <button type="button" onClick={() => openEvidence("on_time_delivery_pct")} className="text-[10.5px] text-[#825D1F] hover:underline">Evidence</button>
          </div>
          <div className="mt-1.5 text-[21px] font-semibold tabular-nums text-[#101C2B]">{formatPct(night_ops.on_time_pct)}</div>
          <div className="text-[11px] text-[#5C6B7C] tabular-nums">15m SLA · Avg {formatDecimal(night_ops.avg_delivered_minutes)} min</div>
        </div>
        <div className="p-4">
          <div className="eyebrow text-[#5C6B7C]">Day SLA Attainment</div>
          <div className="mt-1.5 text-[21px] font-semibold tabular-nums text-[#101C2B]">{formatPct(day_ops.on_time_pct)}</div>
          <div className="text-[11px] text-[#5C6B7C] tabular-nums">10m SLA · Avg {formatDecimal(day_ops.avg_delivered_minutes)} min</div>
        </div>
        <div className="p-4">
          <div className="flex items-center justify-between">
            <span className="eyebrow text-[#5C6B7C]">Night Refund Exposure</span>
            <button type="button" onClick={() => openEvidence("refund_rate_gmv")} className="text-[10.5px] text-[#825D1F] hover:underline">Evidence</button>
          </div>
          <div className="mt-1.5 text-[21px] font-semibold tabular-nums text-[#B34040]">{formatPct(night_ops.refund_rate_pct)}</div>
          <div className="text-[11px] text-[#5C6B7C] tabular-nums">Incidence: {formatPct(night_ops.refund_incidence_pct)} · Day: {formatPct(day_ops.refund_rate_pct)}</div>
        </div>
      </div>

      {/* Methodological Caveat */}
      <div className="border-l-2 border-[#946C29] bg-[#F8F2E6]/70 px-4 py-3 text-[12px] text-[#664818] flex items-start gap-2">
        <Info className="h-4 w-4 shrink-0 text-[#825D1F] mt-0.5" />
        <span>
          <strong>Interpretation discipline:</strong> Promised SLA is <strong>15 minutes</strong> at night vs. <strong>10 minutes</strong> during daytime — higher SLA attainment at night does <em>not</em> indicate faster actual delivery. Repeat purchasing reflects ≥2 night orders inside the selected observation window ({filters.startDate} → {filters.endDate}), not long-term customer retention.
        </span>
      </div>

      <div className="grid grid-cols-1 gap-5 xl:grid-cols-2">
        <Sheet>
          <SectionHeader
            eyebrow="Purchasing Behaviour"
            title="Night Order Frequency Distribution"
            subtitle={`One-time buyers: ${formatCount(customer_summary.one_time_customers)} · Repeat buyers (≥2): ${formatCount(customer_summary.repeat_customers)}`}
          />
          <EChart option={freqOption} height={280} />
        </Sheet>

        <Sheet>
          <SectionHeader
            eyebrow="Service Execution"
            title="Promised SLA Target vs. Actual Delivery Duration"
            subtitle="Comparative averages across delivered orders (0 missing SLA fields)"
          />
          <EChart option={slaOption} height={280} />
        </Sheet>
      </div>

      <Sheet>
        <SectionHeader
          eyebrow="Demand Profile"
          title="Hourly Order Intensity (00:00–23:59 IST)"
          subtitle="Midnight Navy bars denote night window (00:00–03:59 IST)"
        />
        <EChart option={hourlyOption} height={250} />
      </Sheet>

      <Sheet className="overflow-x-auto">
        <SectionHeader
          eyebrow="Regional Operations"
          title="SLA Attainment & Refund Exposure by Market"
          subtitle="Refunded GMV % and refunded-order incidence % are tracked separately"
        />
        <table className="w-full text-[12px] min-w-[700px]">
          <thead>
            <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase tracking-[0.06em] text-[#5C6B7C]">
              <th className="py-2 pr-3 font-semibold">Market</th>
              <th className="py-2 px-3 font-semibold">Band</th>
              <th className="py-2 px-3 text-right font-semibold">Orders</th>
              <th className="py-2 px-3 text-right font-semibold">Promised SLA</th>
              <th className="py-2 px-3 text-right font-semibold">Actual Avg</th>
              <th className="py-2 px-3 text-right font-semibold">SLA Attainment</th>
              <th className="py-2 px-3 text-right font-semibold">Refund GMV %</th>
              <th className="py-2 pl-3 text-right font-semibold">Refund Incidence %</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#ECEAE2]">
            {city_ops.map((r) => (
              <tr key={`${r.city}-${r.day_night_band}`}>
                <td className="py-2 pr-3 font-semibold text-[#101C2B]">{r.city}</td>
                <td className="py-2 px-3 capitalize text-[#5C6B7C]">{r.day_night_band}</td>
                <td className="py-2 px-3 text-right tabular-nums">{formatCount(r.orders)}</td>
                <td className="py-2 px-3 text-right tabular-nums">{formatDecimal(r.avg_promised_minutes, 1)}m</td>
                <td className="py-2 px-3 text-right tabular-nums">{formatDecimal(r.avg_delivered_minutes, 2)}m</td>
                <td className="py-2 px-3 text-right tabular-nums">{formatPct(r.on_time_pct)}</td>
                <td className="py-2 px-3 text-right tabular-nums">{formatPct(r.refund_gmv_pct)}</td>
                <td className="py-2 pl-3 text-right tabular-nums">{formatPct(r.refund_incidence_pct)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </Sheet>
    </div>
  );
}
