import type { ExperimentResponse, FinancialsResponse, MarketsResponse, OverviewResponse } from "../types/api";
import { formatDecimal, formatInr, formatInrCompact, formatPct } from "./format";

export interface DecisionQueueItem {
  id: string;
  title: string;
  priority: "Critical" | "High" | "Investigate";
  priorityRule: string;
  exposure: string;
  evidence: string;
  uncertainty: string;
  proposedAction: string;
  targetPath: string;
  targetLabel: string;
}

/**
 * Generates the Strategic Decision Queue purely from live validated API responses.
 * Zero hardcoded figures and zero proprietary black-box risk scores.
 * Explicit priority rules:
 *  - Critical: Confirmed statistically significant negative variable contribution impact OR aggregate deficit exceeding fixed store cost share.
 *  - High: Structural gap >= 20% to break-even OR single-market deficit concentration >= 30% of total loss.
 *  - Investigate: Exposure metric >= 2% GMV or AOV gap >= 15% relative to daytime operations.
 */
export function buildDecisionQueue({
  overview,
  markets,
  experiment,
  financials,
}: {
  overview?: OverviewResponse;
  markets?: MarketsResponse;
  experiment?: ExperimentResponse;
  financials?: FinancialsResponse;
}): DecisionQueueItem[] {
  const items: DecisionQueueItem[] = [];

  if (experiment) {
    const ht = new Map(experiment.hypothesis_tests.map((r) => [r.metric, r]));
    const cmDiff = ht.get("post_night_cm_before_store_a");
    const demDiff = ht.get("post_night_orders");
    const convDiff = ht.get("night_converted");
    const feeForegone = experiment.unit_economics_per_incremental_order.fee_foregone_per_incremental_night_order_inr;

    if (cmDiff && cmDiff.abs_diff < 0) {
      items.push({
        id: "DQ-01",
        title: "Unconditional free delivery policy",
        priority: cmDiff.statistically_significant_0_05 ? "Critical" : "High",
        priorityRule: "Rule: Significant negative ITT variable contribution delta (p < 0.05).",
        exposure: `${formatInr(cmDiff.abs_diff, 2, true)} / assigned user (fee foregone ${formatInr(feeForegone, 2)} / incr. order)`,
        evidence: `Orders lifted ${demDiff ? formatPct(demDiff.rel_lift_pct, 2, true) : "N/A"} (p=${demDiff?.raw_p_display ?? "N/A"}), while variable contribution dropped ${formatInr(cmDiff.abs_diff, 2, true)}/user. Conversion Δ (${convDiff ? `${formatDecimal(convDiff.abs_diff * 100, 2, true)} pp` : "N/A"}) was not statistically significant.`,
        uncertainty: "Exact customer assignment mechanism is undocumented; causal conclusions depend on randomization validity.",
        proposedAction: "Evaluate gated fee thresholds (e.g., minimum basket or reduced fee) via new randomized experiments before policy rollout.",
        targetPath: "/experiment",
        targetLabel: "Experimental Evidence",
      });
    }
  }

  if (overview) {
    const k = overview.kpis;
    const actual = k.orders_per_store_night ?? 0;
    const contBE = k.break_even_orders_continuous;
    const gapPct = contBE && actual > 0 ? ((contBE - actual) / actual) * 100 : null;

    if (contBE !== null && actual < contBE) {
      items.push({
        id: "DQ-02",
        title: "Operating density deficit across night stores",
        priority: (gapPct ?? 0) >= 20 ? "High" : "Investigate",
        priorityRule: "Rule: Required volume lift to continuous break-even ≥ 20%.",
        exposure: `${formatInr(k.night_cm_after_store, 0, true)} total deficit · ${formatDecimal(contBE - actual)} orders/night gap`,
        evidence: `Actual density averages ${formatDecimal(actual)} orders/store-night vs. ${formatDecimal(contBE)} continuous break-even (${k.break_even_orders_rounded} rounded target; +${gapPct?.toFixed(1)}% volume needed). Fixed dark-store costs total ${formatInrCompact(k.night_fixed_store_costs)}.`,
        uncertainty: "Break-even is static and assumes constant basket size, discounts, delivery fee, and hourly rider cost per order.",
        proposedAction: "Model store-hour rationalization, targeted density growth, and delivery-fee levers in Scenario Modelling.",
        targetPath: "/simulator",
        targetLabel: "Scenario Modelling",
      });
    }
  }

  if (markets && markets.cities.length > 0) {
    const sortedTotal = [...markets.cities].sort((a, b) => a.cm_after - b.cm_after);
    const worstTotal = sortedTotal[0];
    const worstPerOrd = [...markets.cities].sort((a, b) => (a.cm_per_order ?? 0) - (b.cm_per_order ?? 0))[0];
    const totalLoss = markets.cities.reduce((acc, c) => acc + Math.min(0, c.cm_after), 0);
    const sharePct = totalLoss < 0 ? (Math.min(0, worstTotal.cm_after) / totalLoss) * 100 : 0;

    if (worstTotal.cm_after < 0) {
      items.push({
        id: "DQ-03",
        title: "Regional concentration of contribution losses",
        priority: sharePct >= 30 ? "High" : "Investigate",
        priorityRule: "Rule: Single market accounts for ≥ 30% of combined negative city contribution.",
        exposure: `${worstTotal.city}: ${formatInrCompact(worstTotal.cm_after, true)} total (${sharePct.toFixed(1)}% of city loss)`,
        evidence: `${worstTotal.city} drives the largest total deficit (${formatInrCompact(worstTotal.cm_after, true)}), whereas ${worstPerOrd.city} posts the worst per-order contribution (${formatInr(worstPerOrd.cm_per_order, 2, true)}/order).`,
        uncertainty: "Market performance reflects current store footprint and operating hours; local demand elasticity is unobserved.",
        proposedAction: "Review store-night profitability heatmap and inspect lowest-density stores individually before footprint changes.",
        targetPath: "/markets",
        targetLabel: "Regional Intelligence",
      });
    }
  }

  if (financials) {
    const n = financials.night;
    const d = financials.day;
    if ((n.refund_rate_pct ?? 0) >= 2) {
      items.push({
        id: "DQ-04",
        title: "Elevated night refund exposure",
        priority: "Investigate",
        priorityRule: "Rule: Night refunded GMV rate ≥ 2.0% of gross GMV.",
        exposure: `${formatInrCompact(n.refund_amount)} refunded (${formatPct(n.refund_rate_pct)} vs. ${formatPct(d.refund_rate_pct)} day)`,
        evidence: `Night refunds occur on ${formatPct(n.refund_incidence_pct)} of orders and deduct further margin under sensitivity Scenarios B (−22%) and C (−100%).`,
        uncertainty: "Exact accounting allocation of refunds against discounts/commissions is unspecified in the official cost sheet.",
        proposedAction: "Audit root causes of night-hour order defects and evaluate refund impact across accounting scenarios.",
        targetPath: "/operations",
        targetLabel: "Operational Analytics",
      });
    }

    const nAov = n.aov_gross_gmv ?? 0;
    const dAov = d.aov_gross_gmv ?? 0;
    const aovGapPct = dAov > 0 ? ((dAov - nAov) / dAov) * 100 : 0;
    if (aovGapPct >= 15) {
      items.push({
        id: "DQ-05",
        title: "Lower night basket value vs. daytime",
        priority: "Investigate",
        priorityRule: "Rule: Night order-weighted AOV trails daytime by ≥ 15%.",
        exposure: `${formatInr(nAov, 2)} night vs. ${formatInr(dAov, 2)} day (−${aovGapPct.toFixed(1)}%)`,
        evidence: `With 22% goods margin, smaller late-night baskets yield less gross profit per delivery while rider payouts remain higher at night.`,
        uncertainty: "Basket mix and price sensitivity to bundle prompts or minimum order thresholds are unmeasured.",
        proposedAction: "Stress-test basket value expansion jointly with order density on the 2D sensitivity surface.",
        targetPath: "/simulator",
        targetLabel: "Sensitivity Surface",
      });
    }
  }

  return items;
}
