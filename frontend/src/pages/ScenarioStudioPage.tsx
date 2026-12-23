import { useEffect, useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, BookmarkPlus, Download, RotateCcw, Trash2 } from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import { formatCount, formatDecimal, formatInr, formatInrCompact, cn } from "../services/format";
import { Badge, ErrorState, PageLoading, SectionHeader, Sheet } from "../components/ui";
import { EChart } from "../components/EChart";
import type { RefundScenario, SimulatorInputsPayload, SimulatorResultPayload } from "../types/api";

interface SavedPolicy {
  name: string;
  inputs: SimulatorInputsPayload;
  result: SimulatorResultPayload;
}

const SLIDER_SPECS: {
  key: keyof SimulatorInputsPayload;
  label: string;
  min: number;
  max: number;
  step: number;
  unit: string;
}[] = [
  { key: "orders_per_store_night", label: "Orders / Store-Night", min: 0, max: 100, step: 0.5, unit: "ord" },
  { key: "avg_basket_gmv", label: "Average Basket GMV", min: 200, max: 1200, step: 5, unit: "₹" },
  { key: "avg_delivery_fee", label: "Avg Delivery Fee", min: 0, max: 60, step: 1, unit: "₹" },
  { key: "avg_discount_per_order", label: "Avg Discount / Order", min: 0, max: 150, step: 1, unit: "₹" },
  { key: "rider_cost_per_order", label: "Rider Cost / Order", min: 10, max: 120, step: 1, unit: "₹" },
  { key: "packaging_cost_per_order", label: "Packaging Cost / Order", min: 0, max: 30, step: 0.5, unit: "₹" },
  { key: "fixed_cost_per_store_night", label: "Fixed Cost / Store-Night", min: 0, max: 6000, step: 100, unit: "₹" },
  { key: "operating_store_nights", label: "Operating Store-Nights", min: 1, max: 2000, step: 1, unit: "nights" },
  { key: "refund_rate_pct", label: "Refund Rate (% GMV)", min: 0, max: 15, step: 0.1, unit: "%" },
];

export function ScenarioStudioPage() {
  const { pendingPreset, setPendingPreset, showToast } = useApp();
  const [inputs, setInputs] = useState<SimulatorInputsPayload | null>(null);
  const [debouncedInputs, setDebouncedInputs] = useState<SimulatorInputsPayload | null>(null);
  const [activePreset, setActivePreset] = useState<string>("Observed Baseline");
  const [saved, setSaved] = useState<SavedPolicy[]>([]);
  const [saveName, setSaveName] = useState("");

  const baselineQuery = useQuery({
    queryKey: ["simulator-baseline"],
    queryFn: api.simulatorBaseline,
    staleTime: 60 * 60 * 1000,
  });

  useEffect(() => {
    if (baselineQuery.data && !inputs) {
      const base = baselineQuery.data.baseline_inputs;
      if (pendingPreset && baselineQuery.data.presets[pendingPreset]) {
        setInputs(baselineQuery.data.presets[pendingPreset]);
        setDebouncedInputs(baselineQuery.data.presets[pendingPreset]);
        setActivePreset(pendingPreset);
        setPendingPreset(null);
      } else {
        setInputs(base);
        setDebouncedInputs(base);
      }
    } else if (baselineQuery.data && pendingPreset && baselineQuery.data.presets[pendingPreset]) {
      setInputs(baselineQuery.data.presets[pendingPreset]);
      setDebouncedInputs(baselineQuery.data.presets[pendingPreset]);
      setActivePreset(pendingPreset);
      setPendingPreset(null);
    }
  }, [baselineQuery.data, inputs, pendingPreset, setPendingPreset]);

  useEffect(() => {
    if (!inputs) return;
    const id = window.setTimeout(() => setDebouncedInputs(inputs), 150);
    return () => window.clearTimeout(id);
  }, [inputs]);

  const simQuery = useQuery({
    queryKey: ["simulator-run", debouncedInputs],
    queryFn: () => api.simulatorRun(debouncedInputs!),
    enabled: !!debouncedInputs,
    placeholderData: (prev) => prev,
  });

  const baselineResult = baselineQuery.data?.baseline_result;
  const result = simQuery.data?.result ?? baselineResult;

  /* Component-level contribution delta vs baseline (purely Python-engine outputs, zero JS financial math) */
  const leverImpactOption = useMemo(() => {
    if (!baselineResult || !result) return {};
    const items = [
      { label: "Net Revenue Δ", val: result.net_revenue - baselineResult.net_revenue },
      { label: "Rider Cost Impact", val: -(result.rider_costs - baselineResult.rider_costs) },
      { label: "Packaging Impact", val: -(result.packaging_costs - baselineResult.packaging_costs) },
      { label: "Fixed Store Impact", val: -(result.fixed_costs - baselineResult.fixed_costs) },
      { label: "Net CM Change", val: result.cm_after_store - baselineResult.cm_after_store },
    ];
    return {
      tooltip: {
        trigger: "axis",
        axisPointer: { type: "shadow" },
        formatter: (p: { dataIndex: number }[]) =>
          `<div style="font-size:12px"><b>${items[p[0].dataIndex].label}</b><br/>${formatInr(items[p[0].dataIndex].val, 0, true)}</div>`,
      },
      grid: { left: 120, right: 64, top: 14, bottom: 26 },
      xAxis: {
        type: "value",
        axisLabel: { fontSize: 10, color: "#5C6B7C", formatter: (v: number) => formatInrCompact(v, true) },
        splitLine: { lineStyle: { color: "#ECEAE2" } },
      },
      yAxis: {
        type: "category",
        data: items.map((i) => i.label),
        axisLabel: { fontSize: 11, color: "#101C2B" },
        axisLine: { lineStyle: { color: "#DDD9CE" } },
      },
      series: [
        {
          type: "bar",
          barMaxWidth: 22,
          data: items.map((i) => ({
            value: i.val,
            itemStyle: { color: i.val >= 0 ? "#216B53" : "#B34040" },
          })),
          label: {
            show: true,
            position: "right",
            fontSize: 10.5,
            color: "#26384A",
            formatter: (p: { value: number }) => formatInrCompact(p.value, true),
          },
        },
      ],
    };
  }, [baselineResult, result]);

  const heatmapOption = useMemo(() => {
    const hm = simQuery.data?.heatmap;
    if (!hm) return {};
    const data: [number, number, number][] = [];
    hm.values.forEach((row, y) => {
      row.forEach((val, x) => {
        data.push([x, y, val]);
      });
    });
    return {
      tooltip: {
        formatter: (p: { value: [number, number, number] }) => {
          const ord = hm.orders_axis[p.value[0]];
          const bsk = hm.basket_labels[p.value[1]];
          return `<div style="font-size:12px"><b>${ord} orders/night × ${bsk}</b><br/>Projected CM: ${formatInr(p.value[2], 0, true)}<br/><span style="color:#825D1F">Click cell to load assumptions</span></div>`;
        },
      },
      grid: { left: 74, right: 20, top: 14, bottom: 58 },
      xAxis: { type: "category", data: hm.orders_axis.map((v) => `${v}`), name: "Orders per Store-Night", nameLocation: "middle", nameGap: 28, nameTextStyle: { fontSize: 11, color: "#26384A", fontWeight: 600 }, axisLabel: { fontSize: 10.5, color: "#5C6B7C" } },
      yAxis: { type: "category", data: hm.basket_labels, name: "Basket", nameTextStyle: { fontSize: 11, color: "#26384A", fontWeight: 600 }, axisLabel: { fontSize: 10.5, color: "#5C6B7C" } },
      visualMap: {
        min: -1500000,
        max: 1500000,
        orient: "horizontal",
        left: "center",
        bottom: 0,
        inRange: { color: ["#B34040", "#F4F3EF", "#216B53"] },
        text: ["Positive CM", "Deficit CM"],
        textStyle: { fontSize: 10.5, color: "#5C6B7C" },
      },
      series: [{ type: "heatmap", cursor: "pointer", data, emphasis: { itemStyle: { borderColor: "#101C2B", borderWidth: 1.5 } } }],
    };
  }, [simQuery.data]);

  if (baselineQuery.isLoading || !inputs || !result || !baselineResult) return <PageLoading />;
  if (baselineQuery.isError) return <ErrorState message={(baselineQuery.error as Error).message} />;

  const presets = baselineQuery.data?.presets ?? {};
  const delta = simQuery.data?.delta_vs_baseline;

  const updateNum = (key: keyof SimulatorInputsPayload, val: number) => {
    setActivePreset("Custom Policy");
    setInputs((prev) => (prev ? { ...prev, [key]: Number.isFinite(val) ? val : 0 } : prev));
  };

  const resetBaseline = () => {
    setInputs(baselineQuery.data!.baseline_inputs);
    setActivePreset("Observed Baseline");
    showToast("Restored validated observed baseline", "info");
  };

  const handleSave = () => {
    if (saved.length >= 3) {
      showToast("Maximum 3 comparison policies — remove one first", "warning");
      return;
    }
    const label = saveName.trim() || `Policy ${saved.length + 1} (${activePreset})`;
    setSaved((prev) => [...prev, { name: label, inputs: { ...inputs }, result: { ...result } }]);
    setSaveName("");
    showToast(`Saved "${label}" for policy comparison`);
  };

  const exportCsv = () => {
    const rows = [
      ["Policy", "Orders/Night", "Basket GMV", "Fee", "Discount", "Rider", "Packaging", "Fixed/Night", "Refund %", "Total Orders", "Net Revenue", "CM Before Fixed", "CM After Fixed", "CM/Order", "BE Cont.", "BE Target"],
      [
        activePreset,
        inputs.orders_per_store_night,
        inputs.avg_basket_gmv,
        inputs.avg_delivery_fee,
        inputs.avg_discount_per_order,
        inputs.rider_cost_per_order,
        inputs.packaging_cost_per_order,
        inputs.fixed_cost_per_store_night,
        inputs.refund_rate_pct,
        result.total_orders,
        result.net_revenue.toFixed(2),
        result.cm_before_store.toFixed(2),
        result.cm_after_store.toFixed(2),
        result.cm_after_per_order?.toFixed(2) ?? "",
        result.break_even_orders_continuous?.toFixed(2) ?? "",
        result.break_even_orders_rounded ?? "",
      ],
      ...saved.map((s) => [
        s.name,
        s.inputs.orders_per_store_night,
        s.inputs.avg_basket_gmv,
        s.inputs.avg_delivery_fee,
        s.inputs.avg_discount_per_order,
        s.inputs.rider_cost_per_order,
        s.inputs.packaging_cost_per_order,
        s.inputs.fixed_cost_per_store_night,
        s.inputs.refund_rate_pct,
        s.result.total_orders,
        s.result.net_revenue.toFixed(2),
        s.result.cm_before_store.toFixed(2),
        s.result.cm_after_store.toFixed(2),
        s.result.cm_after_per_order?.toFixed(2) ?? "",
        s.result.break_even_orders_continuous?.toFixed(2) ?? "",
        s.result.break_even_orders_rounded ?? "",
      ]),
    ];
    const csv = rows.map((r) => r.join(",")).join("\n");
    const blob = new Blob([csv], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "nightowl_policy_scenarios.csv";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
    showToast("Exported policy assumptions & outcomes CSV");
  };

  return (
    <div className="space-y-6">
      {/* Midnight Navy Baseline vs. Proposed Executive Strip */}
      <section className="bg-[#101C2B] text-white border-t-2 border-t-[#C7AD80]">
        <div className="px-6 py-4 border-b border-white/12 flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap items-center gap-2.5">
            <Badge tone="champagne">Python Engine · Live</Badge>
            <span className="text-[12px] text-[#CBD5E1]">
              Active Policy: <strong className="text-white">{activePreset}</strong>
            </span>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={resetBaseline}
              className="inline-flex items-center gap-1 border border-white/25 px-2.5 py-1 text-[11.5px] text-[#F4F3EF] hover:border-[#C7AD80]"
            >
              <RotateCcw className="h-3 w-3" /> Restore Baseline
            </button>
            <button
              type="button"
              onClick={exportCsv}
              className="inline-flex items-center gap-1 bg-[#C7AD80] px-2.5 py-1 text-[11.5px] font-semibold text-[#101C2B] hover:bg-[#DFD0B4]"
            >
              <Download className="h-3 w-3" /> Export Brief CSV
            </button>
          </div>
        </div>
        <div className="grid grid-cols-2 lg:grid-cols-4 divide-x divide-y lg:divide-y-0 divide-white/10">
          <div className="p-4">
            <div className="eyebrow text-[#C7AD80]">Projected Contribution</div>
            <div className={cn("mt-1.5 text-[23px] font-semibold tabular-nums", result.is_profitable ? "text-[#7ED0B0]" : "text-[#EE9B9B]")}>
              {formatInr(result.cm_after_store, 0, true)}
            </div>
            <div className="text-[11px] text-[#B6C4D4] tabular-nums">
              Baseline: {formatInr(baselineResult.cm_after_store, 0, true)}
            </div>
          </div>
          <div className="p-4">
            <div className="eyebrow text-[#C7AD80]">Δ vs. Baseline</div>
            <div className={cn("mt-1.5 text-[23px] font-semibold tabular-nums", (delta?.cm_after_store ?? 0) >= 0 ? "text-[#7ED0B0]" : "text-[#EE9B9B]")}>
              {formatInr(delta?.cm_after_store ?? 0, 0, true)}
            </div>
            <div className="text-[11px] text-[#B6C4D4] tabular-nums">
              CM / ord: {formatInr(result.cm_after_per_order, 2, true)}
            </div>
          </div>
          <div className="p-4">
            <div className="eyebrow text-[#C7AD80]">Break-Even Density</div>
            <div className={cn("mt-1.5 text-[23px] font-semibold tabular-nums", result.break_even_orders_continuous !== null ? "text-white" : "text-[#EE9B9B]")}>
              {result.break_even_orders_continuous !== null ? `${formatDecimal(result.break_even_orders_continuous)} cont.` : "Unattainable"}
            </div>
            <div className="text-[11px] text-[#B6C4D4] tabular-nums">
              {result.break_even_orders_rounded !== null ? `Operational target: ${result.break_even_orders_rounded} ord.` : "Pre-store CM ≤ 0"}
            </div>
          </div>
          <div className="p-4">
            <div className="eyebrow text-[#C7AD80]">Required Basket for BE</div>
            <div className="mt-1.5 text-[23px] font-semibold tabular-nums text-white">
              {result.required_basket_gmv !== null ? formatInr(result.required_basket_gmv, 2) : "N/A"}
            </div>
            <div className="text-[11px] text-[#B6C4D4] tabular-nums">
              Assumed: {formatInr(inputs.avg_basket_gmv, 2)} · {formatCount(result.total_orders)} ord.
            </div>
          </div>
        </div>
      </section>

      {/* Preset strip */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="flex flex-wrap gap-1.5">
          {Object.keys(presets).map((name) => (
            <button
              key={name}
              type="button"
              onClick={() => {
                setInputs(presets[name]);
                setActivePreset(name);
              }}
              className={cn(
                "border px-2.5 py-1 text-[11.5px] font-medium transition-colors",
                activePreset === name
                  ? "border-[#101C2B] bg-[#101C2B] text-white"
                  : "border-[#DDD9CE] bg-white text-[#26384A] hover:border-[#101C2B]"
              )}
            >
              {name}
            </button>
          ))}
        </div>
        <span className="text-[11px] text-[#5C6B7C] flex items-center gap-1.5">
          <AlertTriangle className="h-3.5 w-3.5 text-[#825D1F]" />
          Deterministic what-if calculations — not causal forecasts.
        </span>
      </div>

      {/* Main Modelling Desk */}
      <div className="grid grid-cols-1 gap-5 xl:grid-cols-12">
        <Sheet className="xl:col-span-5 space-y-3.5">
          <SectionHeader eyebrow="Assumptions Desk" title="Operating & Pricing Levers" subtitle="Edit exact numerical values or adjust sliders" />
          <div className="space-y-3">
            {SLIDER_SPECS.map((s) => {
              const val = Number(inputs[s.key]);
              return (
                <div key={s.key} className="space-y-1">
                  <div className="flex items-center justify-between gap-2 text-[11.5px]">
                    <label htmlFor={`sim-${s.key}`} className="font-medium text-[#26384A]">{s.label}</label>
                    <div className="flex items-center gap-1">
                      {s.unit === "₹" && <span className="text-[#687789]">₹</span>}
                      <input
                        id={`sim-${s.key}`}
                        type="number"
                        step={s.step}
                        min={s.min}
                        max={s.max}
                        title={String(val)}
                        value={Number(val.toFixed(2))}
                        onChange={(e) => updateNum(s.key, Number(e.target.value))}
                        className="w-24 border border-[#DDD9CE] bg-[#F4F3EF] px-2 py-0.5 text-right tabular-nums text-[#101C2B] focus:border-[#101C2B] focus:outline-none"
                      />
                      {s.unit !== "₹" && <span className="text-[#687789] w-8 text-[10.5px]">{s.unit}</span>}
                    </div>
                  </div>
                  <input
                    type="range"
                    aria-label={`${s.label} slider`}
                    min={s.min}
                    max={s.max}
                    step={s.step}
                    value={val}
                    onChange={(e) => updateNum(s.key, Number(e.target.value))}
                    className="w-full inst-slider"
                  />
                </div>
              );
            })}
            <div className="pt-2 border-t border-[#E9E6DE]">
              <label htmlFor="sim-refund-scen" className="block eyebrow text-[#5C6B7C] mb-1.5">Refund Accounting Basis</label>
              <select
                id="sim-refund-scen"
                value={inputs.refund_scenario}
                onChange={(e) => {
                  setActivePreset("Custom Policy");
                  setInputs((prev) => (prev ? { ...prev, refund_scenario: e.target.value as RefundScenario } : prev));
                }}
                className="w-full border border-[#DDD9CE] bg-[#F4F3EF] px-2.5 py-1.5 text-[12px]"
              >
                <option value="A">Scenario A — Official Cost Sheet (0% deduction)</option>
                <option value="B">Scenario B — Margin Reversal Sensitivity (22%)</option>
                <option value="C">Scenario C — Full Refund Stress Test (100%)</option>
              </select>
            </div>
          </div>
        </Sheet>

        <div className="xl:col-span-7 space-y-5">
          {result.break_even_orders_continuous === null && (
            <div className="border-l-2 border-[#B34040] bg-[#F9EDED] px-4 py-3 text-[12px] text-[#8F2E2E]">
              <strong>Finite break-even unattainable:</strong> Pre-store variable contribution is non-positive ({formatInr(result.cm_before_per_order, 2, true)}/order). Increasing volume under these assumptions widens losses.
            </div>
          )}

          <Sheet>
            <SectionHeader
              eyebrow="Component Attribution"
              title="Revenue & Cost Impact vs. Observed Baseline"
              subtitle="Exact deltas computed by the validated Python simulator engine"
            />
            <EChart option={leverImpactOption} height={220} />
          </Sheet>

          {/* Policy Snapshot Comparison */}
          <Sheet>
            <SectionHeader
              eyebrow="Policy Comparison"
              title="Saved Alternative Operating Policies (Max 3)"
              subtitle="Capture snapshots locally to evaluate trade-offs side by side"
            />
            <div className="flex flex-wrap gap-2 mb-3">
              <input
                type="text"
                placeholder="Policy label (e.g., ₹15 fee + 42 ord/night)..."
                value={saveName}
                onChange={(e) => setSaveName(e.target.value)}
                className="flex-1 min-w-[200px] border border-[#DDD9CE] bg-[#F4F3EF] px-2.5 py-1.5 text-[12px]"
              />
              <button
                type="button"
                onClick={handleSave}
                className="inline-flex items-center gap-1 border border-[#101C2B] px-3 py-1.5 text-[12px] font-medium text-[#101C2B] hover:bg-[#101C2B] hover:text-white transition-colors"
              >
                <BookmarkPlus className="h-3.5 w-3.5" /> Save Policy
              </button>
            </div>
            {saved.length > 0 && (
              <div className="overflow-x-auto">
                <table className="w-full text-[11.5px]">
                  <thead>
                    <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase text-[#5C6B7C]">
                      <th className="py-1.5 pr-2">Policy</th>
                      <th className="py-1.5 px-2 text-right">Density</th>
                      <th className="py-1.5 px-2 text-right">Basket</th>
                      <th className="py-1.5 px-2 text-right">Fee</th>
                      <th className="py-1.5 px-2 text-right">CM After Fixed</th>
                      <th className="py-1.5 pl-2"></th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#ECEAE2]">
                    {saved.map((s, idx) => (
                      <tr key={`${s.name}-${idx}`}>
                        <td className="py-2 pr-2 font-medium text-[#101C2B]">{s.name}</td>
                        <td className="py-2 px-2 text-right tabular-nums">{s.inputs.orders_per_store_night}</td>
                        <td className="py-2 px-2 text-right tabular-nums">{formatInr(s.inputs.avg_basket_gmv, 0)}</td>
                        <td className="py-2 px-2 text-right tabular-nums">{formatInr(s.inputs.avg_delivery_fee, 0)}</td>
                        <td className={cn("py-2 px-2 text-right tabular-nums font-semibold", s.result.is_profitable ? "text-[#216B53]" : "text-[#B34040]")}>
                          {formatInr(s.result.cm_after_store, 0, true)}
                        </td>
                        <td className="py-2 pl-2 text-right">
                          <button type="button" onClick={() => setSaved((p) => p.filter((_, i) => i !== idx))} aria-label={`Remove ${s.name}`} className="text-[#687789] hover:text-[#B34040]">
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Sheet>
        </div>
      </div>

      {/* Click-to-Load Interactive 2D Sensitivity Surface */}
      <Sheet>
        <SectionHeader
          eyebrow="Interactive Sensitivity Surface"
          title="Basket Value × Operating Density Contribution Matrix"
          subtitle="Click any coordinate on the surface to load its exact density and basket assumptions into the modelling desk"
          action={
            <Badge tone={simQuery.isFetching ? "warning" : "neutral"}>
              {simQuery.isFetching ? "Computing..." : "Synced w/ Python"}
            </Badge>
          }
        />
        <EChart
          option={heatmapOption}
          height={330}
          onClick={(params: unknown) => {
            const p = params as { value?: [number, number, number] };
            const hm = simQuery.data?.heatmap;
            if (!p?.value || !hm) return;
            const ord = hm.orders_axis[p.value[0]];
            const bsk = hm.basket_axis[p.value[1]];
            if (Number.isFinite(ord) && Number.isFinite(bsk)) {
              setActivePreset("Surface Selection");
              setInputs((prev) =>
                prev
                  ? { ...prev, orders_per_store_night: ord, avg_basket_gmv: bsk }
                  : prev
              );
              showToast(`Loaded ${ord} orders/night × ₹${bsk} basket from surface`, "info");
            }
          }}
        />
      </Sheet>
    </div>
  );
}
