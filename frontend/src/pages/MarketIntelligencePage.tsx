import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import {
  useReactTable,
  getCoreRowModel,
  getSortedRowModel,
  flexRender,
  createColumnHelper,
  type SortingState,
} from "@tanstack/react-table";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowUpDown, X } from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import { formatCount, formatDecimal, formatInr, formatInrCompact, formatPct, cn } from "../services/format";
import { Badge, EmptyState, ErrorState, PageLoading, SectionHeader, Sheet } from "../components/ui";
import { EChart } from "../components/EChart";
import type { MarketsResponse } from "../types/api";

type StoreRow = MarketsResponse["stores"][number];
const colHelper = createColumnHelper<StoreRow>();

export function MarketIntelligencePage() {
  const { filters, setCities, openEvidence } = useApp();
  const [sorting, setSorting] = useState<SortingState>([{ id: "cm_after", desc: false }]);
  const [selectedStore, setSelectedStore] = useState<StoreRow | null>(null);

  const q = useQuery({
    queryKey: ["markets", filters.startDate, filters.endDate, filters.cities.join(","), filters.stores.join(","), filters.scenario, filters.experimentGroup],
    queryFn: () => api.markets(filters),
  });

  /* Separate full-market fetch so the Viability Matrix always shows all 4 cities with active highlight */
  const allCitiesQ = useQuery({
    queryKey: ["markets-all", filters.startDate, filters.endDate, filters.scenario, filters.experimentGroup],
    queryFn: () => api.markets({ ...filters, cities: [], stores: [] }),
  });

  const columns = useMemo(
    () => [
      colHelper.accessor("store_id", { header: "Store", cell: (i) => <span className="font-mono font-semibold text-[#101C2B]">{i.getValue()}</span> }),
      colHelper.accessor("city", { header: "Market" }),
      colHelper.accessor("orders", { header: "Night Orders", cell: (i) => <span className="tabular-nums">{formatCount(i.getValue())}</span> }),
      colHelper.accessor("orders_per_store_night", { header: "Density / Night", cell: (i) => <span className="tabular-nums">{formatDecimal(i.getValue())}</span> }),
      colHelper.accessor("break_even_orders_continuous", {
        header: "Cont. BE",
        cell: (i) => <span className="tabular-nums">{i.getValue() !== null ? formatDecimal(i.getValue()) : "—"}</span>,
      }),
      colHelper.accessor("cm_before_a", { header: "Pre-Store CM", cell: (i) => <span className="tabular-nums">{formatInrCompact(i.getValue(), true)}</span> }),
      colHelper.accessor("cm_after", {
        header: "CM After Fixed",
        cell: (i) => (
          <span className={cn("tabular-nums font-semibold", i.getValue() >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
            {formatInr(i.getValue(), 0, true)}
          </span>
        ),
      }),
      colHelper.accessor("cm_per_order", {
        header: "CM / Order",
        cell: (i) => (
          <span className={cn("tabular-nums font-semibold", (i.getValue() ?? 0) >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
            {formatInr(i.getValue(), 2, true)}
          </span>
        ),
      }),
      colHelper.accessor("profitable_nights_pct", {
        header: "Prof. Nights",
        cell: (i) => <span className="tabular-nums">{formatPct(i.getValue(), 1)}</span>,
      }),
    ],
    []
  );

  const table = useReactTable({
    data: q.data?.stores ?? [],
    columns,
    state: { sorting },
    onSortingChange: setSorting,
    getCoreRowModel: getCoreRowModel(),
    getSortedRowModel: getSortedRowModel(),
  });

  const viabilityMatrixOption = useMemo(() => {
    const cities = allCitiesQ.data?.cities ?? [];
    if (!cities.length) return {};
    const maxOrders = Math.max(...cities.map((c) => c.orders), 1);
    const totalOrd = cities.reduce((a, c) => a + c.orders, 0);
    const totalSN = cities.reduce((a, c) => a + c.store_nights, 0);
    const avgDensity = totalSN > 0 ? totalOrd / totalSN : 0;

    return {
      tooltip: {
        formatter: (p: { data: { city: string; x: number; y: number; orders: number; cmTotal: number; be: number | null } }) => {
          const d = p.data;
          return `<div style="font-size:12px"><b>${d.city}</b><br/>Orders / Store-Night: ${formatDecimal(d.x)}<br/>CM / Order: ${formatInr(d.y, 2, true)}<br/>Total CM: ${formatInr(d.cmTotal, 0, true)}<br/>Night Volume: ${formatCount(d.orders)}<br/>Cont. Break-Even: ${d.be !== null ? formatDecimal(d.be) : "Unattainable"}<br/><span style="color:#825D1F">Click bubble to filter market</span></div>`;
        },
      },
      grid: { left: 66, right: 38, top: 34, bottom: 50 },
      xAxis: {
        type: "value",
        name: "Orders per Store-Night (Operating Density)",
        nameLocation: "middle",
        nameGap: 32,
        nameTextStyle: { fontSize: 11, color: "#26384A", fontWeight: 600 },
        min: 18,
        max: 49,
        axisLabel: { fontSize: 11, color: "#5C6B7C" },
        splitLine: { lineStyle: { color: "#ECEAE2" } },
      },
      yAxis: {
        type: "value",
        name: "CM / Order (₹)",
        nameTextStyle: { fontSize: 11, color: "#26384A", fontWeight: 600 },
        min: -64,
        max: 14,
        axisLabel: { fontSize: 11, color: "#5C6B7C", formatter: (v: number) => `₹${v}` },
        splitLine: { lineStyle: { color: "#ECEAE2" } },
      },
      series: [
        {
          type: "scatter",
          cursor: "pointer",
          data: cities.map((c) => {
            const isSelected = filters.cities.length === 0 || filters.cities.includes(c.city);
            const labelPos: Record<string, "left" | "right" | "top" | "bottom"> = {
              Hyderabad: "bottom",
              Gurugram: "top",
              Mumbai: "bottom",
              Bengaluru: "bottom",
            };
            return {
              value: [c.orders_per_store_night, c.cm_per_order ?? 0],
              city: c.city,
              x: c.orders_per_store_night,
              y: c.cm_per_order ?? 0,
              orders: c.orders,
              cmTotal: c.cm_after,
              be: c.break_even_orders_continuous,
              symbolSize: Math.max(28, Math.sqrt(c.orders / maxOrders) * 60),
              label: {
                show: true,
                position: labelPos[c.city] ?? "top",
                distance: 8,
                fontSize: 11.5,
                fontWeight: 600,
                color: "#101C2B",
                formatter: `${c.city} (${formatInr(c.cm_per_order ?? 0, 0, true)})`,
              },
              itemStyle: {
                color: (c.cm_per_order ?? 0) >= 0 ? "#216B53" : "#B34040",
                opacity: isSelected ? 0.85 : 0.25,
                borderColor: filters.cities.includes(c.city) ? "#C7AD80" : "#101C2B",
                borderWidth: filters.cities.includes(c.city) ? 3 : 1.2,
              },
            };
          }),
          markLine: {
            silent: true,
            symbol: ["none", "none"],
            data: [
              {
                yAxis: 0,
                lineStyle: { color: "#101C2B", type: "dashed", width: 1.5 },
                label: { formatter: "₹0 Break-Even Line", position: "insideStartTop", fontSize: 10, color: "#101C2B", fontWeight: 600 },
              },
              {
                xAxis: Number(avgDensity.toFixed(2)),
                lineStyle: { color: "#946C29", type: "dotted", width: 1.5 },
                label: { formatter: `Mean Density (${avgDensity.toFixed(1)})`, position: "insideEndTop", fontSize: 10, color: "#73521A" },
              },
            ],
          },
        },
      ],
    };
  }, [allCitiesQ.data, filters.cities]);

  const heatmapOption = useMemo(() => {
    const rows = q.data?.store_nights ?? [];
    if (!rows.length) return {};
    const stores = Array.from(new Set(rows.map((r) => r.store_id))).sort();
    const dates = Array.from(new Set(rows.map((r) => r.night_date))).sort();
    const storeIdx = new Map(stores.map((s, i) => [s, i]));
    const dateIdx = new Map(dates.map((d, i) => [d, i]));
    const data = rows.map((r) => [dateIdx.get(r.night_date) ?? 0, storeIdx.get(r.store_id) ?? 0, r.cm_after_store]);
    return {
      tooltip: {
        formatter: (p: { value: [number, number, number] }) => {
          const d = dates[p.value[0]];
          const s = stores[p.value[1]];
          return `<div style="font-size:12px"><b>${s}</b> · ${d}<br/>CM After Fixed: ${formatInr(p.value[2], 2, true)}</div>`;
        },
      },
      grid: { left: 74, right: 20, top: 14, bottom: 58 },
      xAxis: { type: "category", data: dates.map((d) => d.slice(5)), axisLabel: { fontSize: 10, color: "#5C6B7C", rotate: 45 } },
      yAxis: { type: "category", data: stores, axisLabel: { fontSize: 11, color: "#101C2B", fontFamily: "monospace" } },
      visualMap: {
        min: -2500,
        max: 2500,
        calculable: false,
        orient: "horizontal",
        left: "center",
        bottom: 0,
        inRange: { color: ["#B34040", "#F4F3EF", "#216B53"] },
        text: ["Profitable (+₹2.5k)", "Deficit (−₹2.5k)"],
        textStyle: { fontSize: 10.5, color: "#5C6B7C" },
      },
      series: [{ type: "heatmap", data, emphasis: { itemStyle: { borderColor: "#101C2B", borderWidth: 1 } } }],
    };
  }, [q.data]);

  if (q.isLoading) return <PageLoading />;
  if (q.isError) return <ErrorState message={(q.error as Error).message} />;
  if (!q.data || q.data.cities.length === 0) {
    return (
      <EmptyState
        title="No night-enabled stores match the selected scope"
        description="Widen the date range or clear market filters to inspect store-night intelligence."
      />
    );
  }

  const allCities = allCitiesQ.data?.cities ?? q.data.cities;
  const worstPerOrderCity = [...allCities].sort((a, b) => (a.cm_per_order ?? 0) - (b.cm_per_order ?? 0))[0];
  const worstTotalLossCity = [...allCities].sort((a, b) => a.cm_after - b.cm_after)[0];
  const storeNightsForSelected = selectedStore
    ? q.data.store_nights.filter((sn) => sn.store_id === selectedStore.store_id)
    : [];

  return (
    <div className="space-y-6">
      {/* Dual Deficit Distinction */}
      <div className="grid grid-cols-1 md:grid-cols-2 border border-[#DDD9CE] bg-white divide-y md:divide-y-0 md:divide-x divide-[#E9E6DE]">
        <div className="p-5 border-l-2 border-l-[#B34040]">
          <div className="eyebrow text-[#8F2E2E]">Worst Contribution per Order</div>
          <div className="mt-1.5 flex items-baseline justify-between gap-2">
            <span className="text-[20px] font-semibold text-[#101C2B]">{worstPerOrderCity.city}</span>
            <span className="text-[19px] font-semibold text-[#B34040] tabular-nums">
              {formatInr(worstPerOrderCity.cm_per_order, 2, true)} / ord
            </span>
          </div>
          <p className="mt-1 text-[11.5px] text-[#5C6B7C] tabular-nums">
            Total deficit: {formatInr(worstPerOrderCity.cm_after, 0, true)} · {formatDecimal(worstPerOrderCity.orders_per_store_night)} orders/night
          </p>
        </div>
        <div className="p-5 border-l-2 border-l-[#946C29]">
          <div className="eyebrow text-[#825D1F]">Largest Total Contribution Deficit</div>
          <div className="mt-1.5 flex items-baseline justify-between gap-2">
            <span className="text-[20px] font-semibold text-[#101C2B]">{worstTotalLossCity.city}</span>
            <span className="text-[19px] font-semibold text-[#B34040] tabular-nums">
              {formatInr(worstTotalLossCity.cm_after, 0, true)}
            </span>
          </div>
          <p className="mt-1 text-[11.5px] text-[#5C6B7C] tabular-nums">
            Per order: {formatInr(worstTotalLossCity.cm_per_order, 2, true)} · {formatDecimal(worstTotalLossCity.orders_per_store_night)} orders/night
          </p>
        </div>
      </div>

      {/* Signature Financial Viability Matrix */}
      <Sheet>
        <SectionHeader
          eyebrow="Signature Matrix"
          title="Regional Financial Viability Matrix"
          subtitle="X: Operating density (orders/store-night) · Y: Contribution/order (₹) · Bubble size: Night volume · Click a market to filter stores"
          action={
            <div className="flex items-center gap-3">
              {filters.cities.length > 0 && (
                <button
                  type="button"
                  onClick={() => setCities([])}
                  className="text-[11.5px] font-semibold text-[#825D1F] hover:underline"
                >
                  Clear market filter ({filters.cities.join(", ")})
                </button>
              )}
              <button
                type="button"
                onClick={() => openEvidence("orders_per_store_night")}
                className="text-[11.5px] font-semibold text-[#101C2B] hover:text-[#825D1F]"
              >
                Density formula
              </button>
            </div>
          }
        />
        <EChart
          option={viabilityMatrixOption}
          height={350}
          onClick={(params: unknown) => {
            const p = params as { data?: { city?: string } };
            const city = p?.data?.city;
            if (!city) return;
            const same = filters.cities.length === 1 && filters.cities[0] === city;
            setCities(same ? [] : [city]);
          }}
        />
      </Sheet>

      {/* Regional Summary Ledger */}
      <Sheet className="overflow-x-auto">
        <SectionHeader
          eyebrow="Store Intelligence"
          title={`Night-Enabled Store Ranking (${q.data.stores.length} stores)`}
          subtitle="Click column headers to sort · Click any store row to open its nightly operating evidence drawer"
        />
        <table className="w-full text-[12px] min-w-[820px]">
          <thead>
            {table.getHeaderGroups().map((hg) => (
              <tr key={hg.id} className="border-b border-[#101C2B] text-left text-[10.5px] uppercase tracking-[0.06em] text-[#5C6B7C]">
                {hg.headers.map((h) => (
                  <th key={h.id} className="py-2 px-2.5 font-semibold whitespace-nowrap">
                    <button
                      type="button"
                      onClick={h.column.getToggleSortingHandler()}
                      className="inline-flex items-center gap-1 hover:text-[#101C2B]"
                    >
                      {flexRender(h.column.columnDef.header, h.getContext())}
                      <ArrowUpDown className="h-3 w-3 opacity-60" />
                    </button>
                  </th>
                ))}
              </tr>
            ))}
          </thead>
          <tbody className="divide-y divide-[#ECEAE2]">
            {table.getRowModel().rows.map((row) => (
              <tr
                key={row.id}
                onClick={() => setSelectedStore(row.original)}
                className="cursor-pointer hover:bg-[#F4F3EF] transition-colors"
              >
                {row.getVisibleCells().map((cell) => (
                  <td key={cell.id} className="py-2.5 px-2.5 whitespace-nowrap">
                    {flexRender(cell.column.columnDef.cell, cell.getContext())}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </Sheet>

      {/* Store-Night Heatmap */}
      <Sheet>
        <SectionHeader
          eyebrow="Operating Calendar"
          title="Store-Night Profitability Heatmap"
          subtitle="Includes all eligible operating nights (including zero-order nights) · No unverified geographic coordinates used"
        />
        <EChart option={heatmapOption} height={Math.max(280, q.data.stores.length * 24 + 90)} />
      </Sheet>

      {/* Store Detail Evidence Drawer */}
      <AnimatePresence>
        {selectedStore && (
          <>
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              className="fixed inset-0 z-50 bg-[#101C2B]/40"
              onClick={() => setSelectedStore(null)}
            />
            <motion.aside
              role="dialog"
              aria-modal="true"
              aria-label={`Store evidence for ${selectedStore.store_id}`}
              initial={{ x: "100%" }}
              animate={{ x: 0 }}
              exit={{ x: "100%" }}
              transition={{ type: "tween", duration: 0.2 }}
              className="fixed right-0 top-0 bottom-0 z-50 w-full max-w-[460px] bg-white border-l border-[#C7AD80]/60 shadow-2xl flex flex-col"
            >
              <div className="flex items-start justify-between bg-[#101C2B] text-white px-5 py-4 border-b border-[#C7AD80]/40">
                <div>
                  <Badge tone="champagne">{selectedStore.city}</Badge>
                  <h2 className="mt-1.5 text-[18px] font-semibold font-mono">{selectedStore.store_id}</h2>
                </div>
                <button type="button" onClick={() => setSelectedStore(null)} aria-label="Close store drawer" className="p-1.5 text-[#B6C4D4] hover:text-white">
                  <X className="h-4 w-4" />
                </button>
              </div>
              <div className="flex-1 overflow-y-auto p-5 space-y-5 text-[12.5px]">
                <div className="grid grid-cols-2 gap-4 border-b border-[#E9E6DE] pb-4">
                  <div>
                    <div className="eyebrow text-[#5C6B7C]">CM After Fixed</div>
                    <div className={cn("mt-1 text-[18px] font-semibold tabular-nums", selectedStore.cm_after >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
                      {formatInr(selectedStore.cm_after, 2, true)}
                    </div>
                  </div>
                  <div>
                    <div className="eyebrow text-[#5C6B7C]">CM / Order</div>
                    <div className={cn("mt-1 text-[18px] font-semibold tabular-nums", (selectedStore.cm_per_order ?? 0) >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
                      {formatInr(selectedStore.cm_per_order, 2, true)}
                    </div>
                  </div>
                  <div>
                    <div className="eyebrow text-[#5C6B7C]">Density / Night</div>
                    <div className="mt-1 text-[16px] font-semibold tabular-nums">{formatDecimal(selectedStore.orders_per_store_night)}</div>
                  </div>
                  <div>
                    <div className="eyebrow text-[#5C6B7C]">Profitable Nights</div>
                    <div className="mt-1 text-[16px] font-semibold tabular-nums">{formatPct(selectedStore.profitable_nights_pct, 1)}</div>
                  </div>
                </div>
                <div className="text-[11.5px] text-[#5C6B7C] tabular-nums">
                  {selectedStore.store_nights} operating nights · {selectedStore.zero_order_nights} zero-order nights · Fixed store cost {formatInr(selectedStore.fixed_cost, 0)}
                </div>
                <div>
                  <div className="eyebrow text-[#5C6B7C] mb-2">Operating Nights Ledger</div>
                  <div className="max-h-[400px] overflow-y-auto border border-[#DDD9CE]">
                    <table className="w-full text-[11.5px]">
                      <thead className="sticky top-0 bg-[#F4F3EF] border-b border-[#DDD9CE]">
                        <tr>
                          <th className="py-1.5 px-3 text-left font-semibold">Date</th>
                          <th className="py-1.5 px-3 text-right font-semibold">Orders</th>
                          <th className="py-1.5 px-3 text-right font-semibold">CM After Fixed</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#ECEAE2]">
                        {storeNightsForSelected.map((sn) => (
                          <tr key={sn.night_date}>
                            <td className="py-1.5 px-3 font-mono text-[#26384A]">{sn.night_date}</td>
                            <td className="py-1.5 px-3 text-right tabular-nums">{sn.delivered_orders}</td>
                            <td className={cn("py-1.5 px-3 text-right tabular-nums font-medium", sn.cm_after_store >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
                              {formatInr(sn.cm_after_store, 2, true)}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            </motion.aside>
          </>
        )}
      </AnimatePresence>
    </div>
  );
}
