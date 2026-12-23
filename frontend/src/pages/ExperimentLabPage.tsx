import { useMemo, useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { AlertTriangle, Lock } from "lucide-react";
import { api } from "../services/api";
import { useApp } from "../context/AppContext";
import { formatCount, formatDecimal, formatInr, formatPct, cn } from "../services/format";
import { Badge, ErrorState, PageLoading, SectionHeader, Sheet } from "../components/ui";
import { EChart } from "../components/EChart";
import type { HypothesisRow } from "../types/api";

type ExpTab = "summary" | "evidence" | "regional" | "integrity";

function buildForestOption(rows: HypothesisRow[], unitLabel: string, fmtVal: (v: number) => string) {
  if (!rows.length) return {};
  const cats = rows.map((r) => r.label);
  const allVals = rows.flatMap((r) => [r.ci_95_low, r.ci_95_high, 0]);
  const minV = Math.min(...allVals);
  const maxV = Math.max(...allVals);
  const pad = Math.max((maxV - minV) * 0.14, 0.01);

  return {
    tooltip: {
      trigger: "axis",
      axisPointer: { type: "line" },
      formatter: (params: { dataIndex: number }[]) => {
        const r = rows[params[0].dataIndex];
        return `<div style="font-size:12px"><b>${r.label}</b><br/>Δ (T − C): ${fmtVal(r.abs_diff)}<br/>95% CI: [${fmtVal(r.ci_95_low)}, ${fmtVal(r.ci_95_high)}]<br/>Raw p: ${r.raw_p_display}${r.adj_p_display ? `<br/>Holm p: ${r.adj_p_display}` : ""}</div>`;
      },
    },
    grid: { left: 265, right: 32, top: 26, bottom: 46 },
    xAxis: {
      type: "value",
      name: unitLabel,
      nameLocation: "middle",
      nameGap: 30,
      nameTextStyle: { fontSize: 10.5, color: "#26384A", fontWeight: 600 },
      min: Number((minV - pad).toFixed(4)),
      max: Number((maxV + pad).toFixed(4)),
      axisLabel: { fontSize: 10.5, color: "#5C6B7C", formatter: (v: number) => fmtVal(v) },
      splitLine: { lineStyle: { color: "#ECEAE2" } },
    },
    yAxis: {
      type: "category",
      data: cats,
      axisLabel: { fontSize: 11, color: "#101C2B", width: 245, overflow: "break", lineHeight: 14 },
      axisLine: { lineStyle: { color: "#DDD9CE" } },
    },
    series: [
      {
        name: "95% CI",
        type: "custom",
        renderItem: (
          _params: unknown,
          apiRef: {
            value: (idx: number) => number;
            coord: (pt: [number, number]) => [number, number];
          }
        ) => {
          const yIdx = apiRef.value(0);
          const low = apiRef.coord([apiRef.value(1), yIdx]);
          const high = apiRef.coord([apiRef.value(2), yIdx]);
          return {
            type: "group",
            children: [
              { type: "line", shape: { x1: low[0], y1: low[1], x2: high[0], y2: high[1] }, style: { stroke: "#101C2B", lineWidth: 2 } },
              { type: "line", shape: { x1: low[0], y1: low[1] - 5, x2: low[0], y2: low[1] + 5 }, style: { stroke: "#101C2B", lineWidth: 2 } },
              { type: "line", shape: { x1: high[0], y1: high[1] - 5, x2: high[0], y2: high[1] + 5 }, style: { stroke: "#101C2B", lineWidth: 2 } },
            ],
          };
        },
        data: rows.map((r, i) => [i, r.ci_95_low, r.ci_95_high]),
        markLine: {
          silent: true,
          symbol: ["none", "none"],
          lineStyle: { color: "#B34040", type: "dashed", width: 1.5 },
          label: { show: true, formatter: "Zero (No Effect)", fontSize: 9.5, color: "#8F2E2E" },
          data: [{ xAxis: 0 }],
        },
      },
      {
        name: "Point Estimate",
        type: "scatter",
        symbolSize: 9,
        data: rows.map((r, i) => ({
          value: [r.abs_diff, i],
          itemStyle: {
            color: r.statistically_significant_0_05 ? (r.abs_diff >= 0 ? "#216B53" : "#B34040") : "#687789",
          },
        })),
      },
    ],
  };
}

export function ExperimentLabPage() {
  const { openEvidence } = useApp();
  const [tab, setTab] = useState<ExpTab>("summary");

  const q = useQuery({
    queryKey: ["experiment"],
    queryFn: api.experiment,
    staleTime: 30 * 60 * 1000,
  });

  const demandRows = useMemo(
    () => (q.data?.hypothesis_tests ?? []).filter((r) => r.metric.includes("orders")),
    [q.data]
  );
  const inrRows = useMemo(
    () =>
      (q.data?.hypothesis_tests ?? []).filter(
        (r) =>
          r.metric.includes("cm_") ||
          r.metric.includes("gmv") ||
          r.metric.includes("net_rev") ||
          r.metric.includes("refund")
      ),
    [q.data]
  );

  const demandForest = useMemo(
    () => buildForestOption(demandRows, "Difference (Orders / Assigned Customer)", (v) => formatDecimal(v, 3, true)),
    [demandRows]
  );
  const inrForest = useMemo(
    () => buildForestOption(inrRows, "Difference (₹ / Assigned Customer)", (v) => formatInr(v, 1, true)),
    [inrRows]
  );

  if (q.isLoading) return <PageLoading />;
  if (q.isError) return <ErrorState message={(q.error as Error).message} />;
  if (!q.data) return null;

  const {
    population,
    hypothesis_tests,
    integrity_checks,
    city_analysis,
    incremental_economics,
    unit_economics_per_incremental_order,
    city_interaction_tests,
    cuped,
  } = q.data;

  const primaryDemand = hypothesis_tests.find((r) => r.metric === "post_night_orders");
  const primaryEcon = hypothesis_tests.find((r) => r.metric === "post_night_cm_before_store_a");
  const convRow = hypothesis_tests.find((r) => r.metric === "night_converted");

  const verdictText =
    primaryDemand?.statistically_significant_0_05 &&
    primaryDemand.abs_diff > 0 &&
    primaryEcon?.statistically_significant_0_05 &&
    primaryEcon.abs_diff < 0
      ? "Do Not Roll Out Unconditionally — Demand Gain Offset by Margin Erosion"
      : "Inconclusive — Additional Experimental Evidence Required";

  const tabs: { key: ExpTab; label: string }[] = [
    { key: "summary", label: "Demand vs. Economics" },
    { key: "evidence", label: "Statistical Evidence & CUPED" },
    { key: "regional", label: "Regional Heterogeneity" },
    { key: "integrity", label: "Experiment Integrity" },
  ];

  return (
    <div className="space-y-6">
      {/* Institutional Research Dossier Header */}
      <section className="bg-[#101C2B] text-white border-t-2 border-t-[#C7AD80]">
        <div className="p-6 border-b border-white/12 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-2 max-w-3xl">
            <div className="flex flex-wrap items-center gap-2">
              <Badge tone="champagne">Dossier · EXP-NIGHT-FD-2026</Badge>
              <span className="inline-flex items-center gap-1 text-[11px] text-[#B6C4D4]">
                <Lock className="h-3 w-3" /> Fixed ITT Population · N = {formatCount(population.total_assigned)}
              </span>
            </div>
            <h2 className="text-[22px] sm:text-[26px] font-semibold tracking-tight leading-snug">
              Does unconditional free night delivery justify lost fee revenue?
            </h2>
            <p className="text-[12.5px] text-[#CBD5E1] leading-relaxed">
              Control (₹25 night delivery fee, n={formatCount(population.control)}, {formatCount(population.zero_night_control)} zero-night) vs. Treatment (₹0 night delivery fee, n={formatCount(population.free_delivery)}, {formatCount(population.zero_night_free_delivery)} zero-night) · Window: 28 Sep – 22 Nov 2026 IST.
            </p>
          </div>
          <div className="shrink-0 border border-[#E7C6C6]/45 bg-[#B34040]/20 px-4 py-3 max-w-xs">
            <div className="eyebrow text-[#EE9B9B] mb-1">Policy Verdict</div>
            <div className="text-[12.5px] font-semibold text-white leading-snug">{verdictText}</div>
            <div className="text-[10.5px] text-[#E2C2C2] mt-1">Rule: Demand p&lt;0.05 (+), Var. CM p&lt;0.05 (−)</div>
          </div>
        </div>

        {/* Contrast Strip */}
        <div className="grid grid-cols-2 lg:grid-cols-4 divide-x divide-y lg:divide-y-0 divide-white/10">
          <div className="p-4">
            <div className="flex items-center justify-between">
              <span className="eyebrow text-[#C7AD80]">Night Demand Lift</span>
              <button type="button" onClick={() => openEvidence("exp_night_orders_lift")} className="text-[10.5px] text-[#B6C4D4] hover:text-white">Evidence</button>
            </div>
            <div className="mt-1.5 text-[24px] font-semibold tabular-nums text-[#7ED0B0]">
              {primaryDemand ? formatPct(primaryDemand.rel_lift_pct, 2, true) : "—"}
            </div>
            <div className="text-[11px] text-[#B6C4D4]">p = {primaryDemand?.raw_p_display}</div>
          </div>
          <div className="p-4">
            <div className="eyebrow text-[#C7AD80]">Night Conversion Δ</div>
            <div className="mt-1.5 text-[24px] font-semibold tabular-nums text-white">
              {convRow ? `${formatDecimal(convRow.abs_diff * 100, 2, true)} pp` : "—"}
            </div>
            <div className="text-[11px] text-[#B6C4D4]">Holm p = {convRow?.adj_p_display} (n.s.)</div>
          </div>
          <div className="p-4">
            <div className="flex items-center justify-between">
              <span className="eyebrow text-[#C7AD80]">Variable CM Δ / User</span>
              <button type="button" onClick={() => openEvidence("exp_variable_cm_diff")} className="text-[10.5px] text-[#B6C4D4] hover:text-white">Evidence</button>
            </div>
            <div className="mt-1.5 text-[24px] font-semibold tabular-nums text-[#EE9B9B]">
              {primaryEcon ? formatInr(primaryEcon.abs_diff, 2, true) : "—"}
            </div>
            <div className="text-[11px] text-[#B6C4D4]">p = {primaryEcon?.raw_p_display} · Pre-store</div>
          </div>
          <div className="p-4">
            <div className="eyebrow text-[#C7AD80]">Fee Foregone / Incr. Ord</div>
            <div className="mt-1.5 text-[24px] font-semibold tabular-nums text-[#E6CC99]">
              {formatInr(unit_economics_per_incremental_order.fee_foregone_per_incremental_night_order_inr, 2)}
            </div>
            <div className="text-[11px] text-[#B6C4D4]">Static ratio on ITT deltas</div>
          </div>
        </div>
      </section>

      {/* Sub-navigation Tabs */}
      <div className="flex flex-wrap border-b border-[#DDD9CE]">
        {tabs.map((t) => (
          <button
            key={t.key}
            type="button"
            onClick={() => setTab(t.key)}
            className={cn(
              "px-4 py-2.5 text-[12.5px] font-medium border-b-2 transition-colors",
              tab === t.key ? "border-[#101C2B] text-[#101C2B]" : "border-transparent text-[#5C6B7C] hover:text-[#101C2B]"
            )}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "summary" && (
        <div className="space-y-5">
          <div className="grid grid-cols-1 gap-5">
            <Sheet>
              <SectionHeader
                eyebrow="Demand Effects"
                title="Orders / Assigned Customer (95% CI)"
                subtitle="Separate axis — never mixed with monetary deltas"
              />
              <EChart option={demandForest} height={Math.max(250, demandRows.length * 46 + 80)} />
            </Sheet>
            <Sheet>
              <SectionHeader
                eyebrow="Economic Effects"
                title="Monetary Impact / Assigned Customer (95% CI)"
                subtitle="Refund Scenarios A/B/C and revenue deltas in ₹"
              />
              <EChart option={inrForest} height={Math.max(320, inrRows.length * 40 + 80)} />
            </Sheet>
          </div>

          <Sheet className="overflow-x-auto">
            <SectionHeader
              eyebrow="Counterfactual Scale"
              title="Full-Rollout Projections (NOT Realized Experiment Loss)"
              subtitle="Per-assigned-user ITT deltas scaled linearly assuming constant treatment effects"
            />
            <table className="w-full text-[12px] min-w-[680px]">
              <thead>
                <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase tracking-[0.06em] text-[#5C6B7C]">
                  <th className="py-2 pr-3 font-semibold">Target Population</th>
                  <th className="py-2 px-3 font-semibold">Metric</th>
                  <th className="py-2 px-3 text-right font-semibold">Per-User Δ</th>
                  <th className="py-2 px-3 text-right font-semibold">Projected Total Δ</th>
                  <th className="py-2 pl-3 text-right font-semibold">95% CI</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#ECEAE2]">
                {incremental_economics.map((r, i) => (
                  <tr key={`${r.population_label}-${r.metric}-${i}`}>
                    <td className="py-2 pr-3 font-medium text-[#101C2B]">{r.population_label} ({formatCount(r.population_size)})</td>
                    <td className="py-2 px-3 text-[#26384A]">{r.metric}</td>
                    <td className="py-2 px-3 text-right tabular-nums">{formatDecimal(r.per_assigned_user_diff, 4, true)}</td>
                    <td className={cn("py-2 px-3 text-right tabular-nums font-semibold", r.projected_total_diff >= 0 ? "text-[#216B53]" : "text-[#B34040]")}>
                      {r.metric.toLowerCase().includes("order")
                        ? formatCount(r.projected_total_diff)
                        : formatInr(r.projected_total_diff, 2, true)}
                    </td>
                    <td className="py-2 pl-3 text-right tabular-nums text-[#5C6B7C]">
                      [{r.metric.toLowerCase().includes("order") ? formatCount(r.projected_ci_95_low) : formatInr(r.projected_ci_95_low, 0, true)}, {r.metric.toLowerCase().includes("order") ? formatCount(r.projected_ci_95_high) : formatInr(r.projected_ci_95_high, 0, true)}]
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Sheet>

          <div className="border-l-2 border-[#946C29] bg-[#F8F2E6]/70 px-4 py-3 text-[12px] text-[#664818] flex items-start gap-2">
            <AlertTriangle className="h-4 w-4 shrink-0 mt-0.5 text-[#825D1F]" />
            <span>
              <strong>Causal qualification:</strong> No statistically significant conversion increase was detected (Holm p = {convRow?.adj_p_display ?? "N/A"}), and no statistically significant evidence of daytime cannibalization was observed. Results are consistent with increased ordering frequency among night-ordering customers. Because the exact customer assignment mechanism is undocumented, causal interpretation remains conditional on randomization validity.
            </span>
          </div>
        </div>
      )}

      {tab === "evidence" && (
        <div className="space-y-5">
          <Sheet className="overflow-x-auto">
            <SectionHeader
              eyebrow="Inference Ledger"
              title="Hypothesis Test Results (α = 0.05 · Holm Step-Down Secondary Family)"
              subtitle="10,000-iteration customer-level bootstraps · Extreme numerical underflow shown as < 1e-300"
            />
            <table className="w-full text-[12px] min-w-[880px]">
              <thead>
                <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase tracking-[0.06em] text-[#5C6B7C]">
                  <th className="py-2 pr-2 font-semibold">Outcome</th>
                  <th className="py-2 px-2 font-semibold">Family</th>
                  <th className="py-2 px-2 text-right font-semibold">Control</th>
                  <th className="py-2 px-2 text-right font-semibold">Treatment</th>
                  <th className="py-2 px-2 text-right font-semibold">Δ (T − C)</th>
                  <th className="py-2 px-2 text-right font-semibold">95% CI</th>
                  <th className="py-2 px-2 text-right font-semibold">Raw p</th>
                  <th className="py-2 px-2 text-right font-semibold">Holm p</th>
                  <th className="py-2 pl-2 text-center font-semibold">Sig.</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#ECEAE2]">
                {hypothesis_tests.map((r) => (
                  <tr key={r.metric}>
                    <td className="py-2 pr-2 font-medium text-[#101C2B]">{r.label}</td>
                    <td className="py-2 px-2 text-[#5C6B7C] capitalize">{r.family.replace("_", " ")}</td>
                    <td className="py-2 px-2 text-right tabular-nums">{formatDecimal(r.control_mean, 4)}</td>
                    <td className="py-2 px-2 text-right tabular-nums">{formatDecimal(r.treatment_mean, 4)}</td>
                    <td className="py-2 px-2 text-right tabular-nums font-semibold">{formatDecimal(r.abs_diff, 4, true)}</td>
                    <td className="py-2 px-2 text-right tabular-nums text-[#5C6B7C]">[{formatDecimal(r.ci_95_low, 3)}, {formatDecimal(r.ci_95_high, 3)}]</td>
                    <td className="py-2 px-2 text-right font-mono">{r.raw_p_display}</td>
                    <td className="py-2 px-2 text-right font-mono">{r.adj_p_display ?? "—"}</td>
                    <td className="py-2 pl-2 text-center">
                      <Badge tone={r.statistically_significant_0_05 ? "positive" : "neutral"}>
                        {r.statistically_significant_0_05 ? "Yes" : "No"}
                      </Badge>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </Sheet>

          {cuped.length > 0 && (
            <Sheet className="overflow-x-auto">
              <SectionHeader
                eyebrow="Variance Reduction"
                title="CUPED Precision Adjustment (Pre-Treatment Covariate Only)"
                subtitle="Compares unadjusted ITT against covariate-adjusted estimate"
              />
              <table className="w-full text-[12px] min-w-[600px]">
                <thead>
                  <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase tracking-[0.06em] text-[#5C6B7C]">
                    <th className="py-2 pr-3 font-semibold">Outcome</th>
                    <th className="py-2 px-3 text-right font-semibold">Unadjusted Δ (SE)</th>
                    <th className="py-2 px-3 text-right font-semibold">CUPED Δ (SE)</th>
                    <th className="py-2 px-3 text-right font-semibold">Var. Reduction</th>
                    <th className="py-2 pl-3 text-right font-semibold">CUPED p</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#ECEAE2]">
                  {cuped.map((c) => (
                    <tr key={c.outcome}>
                      <td className="py-2 pr-3 font-mono text-[#101C2B]">{c.outcome}</td>
                      <td className="py-2 px-3 text-right tabular-nums">{formatDecimal(c.unadjusted_diff, 4, true)} ({formatDecimal(c.unadjusted_se, 4)})</td>
                      <td className="py-2 px-3 text-right tabular-nums">{formatDecimal(c.cuped_adjusted_diff, 4, true)} ({formatDecimal(c.cuped_adjusted_se, 4)})</td>
                      <td className="py-2 px-3 text-right tabular-nums">{formatPct(c.variance_reduction_pct)}</td>
                      <td className="py-2 pl-3 text-right font-mono">{c.cuped_adjusted_p_value < 1e-12 ? c.cuped_adjusted_p_value.toExponential(2) : c.cuped_adjusted_p_value.toFixed(6)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Sheet>
          )}
        </div>
      )}

      {tab === "regional" && (
        <Sheet className="overflow-x-auto">
          <SectionHeader
            eyebrow="Exploratory Subgroup Evaluation"
            title="Regional Treatment Effects & HC3 Wald Interaction Tests"
            subtitle={`Interaction Wald p-values: ${Object.entries(city_interaction_tests).map(([k, v]) => `${k} p=${v.p_value.toFixed(3)}`).join(" · ")}`}
          />
          <table className="w-full text-[12px] min-w-[720px]">
            <thead>
              <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase tracking-[0.06em] text-[#5C6B7C]">
                <th className="py-2 pr-2 font-semibold">Market</th>
                <th className="py-2 px-2 font-semibold">Metric</th>
                <th className="py-2 px-2 text-right font-semibold">n (Ctrl / Treat)</th>
                <th className="py-2 px-2 text-right font-semibold">Δ (T − C)</th>
                <th className="py-2 px-2 text-right font-semibold">Raw p</th>
                <th className="py-2 pl-2 text-right font-semibold">Holm p</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#ECEAE2]">
              {city_analysis.map((r, i) => (
                <tr key={`${r.city}-${r.metric}-${i}`}>
                  <td className="py-2 pr-2 font-semibold text-[#101C2B]">{r.city}</td>
                  <td className="py-2 px-2 text-[#26384A]">{r.label}</td>
                  <td className="py-2 px-2 text-right tabular-nums">{formatCount(r.n_control)} / {formatCount(r.n_treatment)}</td>
                  <td className="py-2 px-2 text-right tabular-nums font-semibold">{formatDecimal(r.abs_diff, 4, true)}</td>
                  <td className="py-2 px-2 text-right font-mono">{r.raw_p_display}</td>
                  <td className="py-2 pl-2 text-right font-mono">{r.adj_p_display ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Sheet>
      )}

      {tab === "integrity" && (
        <Sheet className="overflow-x-auto">
          <SectionHeader
            eyebrow="Randomization Audit"
            title="Experiment Integrity & Covariate Balance Checks"
            subtitle="Passing SRM/balance tests does not prove randomization validity when the assignment mechanism is undocumented"
          />
          <table className="w-full text-[12px] min-w-[780px]">
            <thead>
              <tr className="border-b border-[#101C2B] text-left text-[10.5px] uppercase tracking-[0.06em] text-[#5C6B7C]">
                <th className="py-2 pr-3 font-semibold">Check</th>
                <th className="py-2 px-2 font-semibold">Category</th>
                <th className="py-2 px-2 font-semibold">Control</th>
                <th className="py-2 px-2 font-semibold">Treatment</th>
                <th className="py-2 px-2 font-semibold">Metric / SMD</th>
                <th className="py-2 px-2 text-center font-semibold">Status</th>
                <th className="py-2 pl-2 font-semibold">Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#ECEAE2]">
              {integrity_checks.map((c, i) => (
                <tr key={`${c.check_name}-${i}`}>
                  <td className="py-2 pr-3 font-medium text-[#101C2B]">{c.check_name}</td>
                  <td className="py-2 px-2 text-[#5C6B7C]">{c.category}</td>
                  <td className="py-2 px-2 tabular-nums text-[#26384A]">{c.control_value}</td>
                  <td className="py-2 px-2 tabular-nums text-[#26384A]">{c.treatment_value}</td>
                  <td className="py-2 px-2 tabular-nums text-[#26384A]">{c.metric_or_smd}</td>
                  <td className="py-2 px-2 text-center">
                    <Badge tone={c.status.toUpperCase().includes("PASS") ? "positive" : "warning"}>{c.status}</Badge>
                  </td>
                  <td className="py-2 pl-2 text-[#5C6B7C] max-w-[260px]">{c.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Sheet>
      )}
    </div>
  );
}
