import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AppProvider } from "../context/AppContext";
import { DecisionIntelligencePage } from "../pages/DecisionIntelligencePage";

vi.mock("../components/EChart", () => ({
  EChart: () => <div data-testid="mock-echart" />,
}));

function wrap(ui: JSX.Element) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={["/decision-intelligence"]}>
        <AppProvider>{ui}</AppProvider>
      </MemoryRouter>
    </QueryClientProvider>
  );
}

const mockCaps = {
  feature_name: "Explainable Decision Intelligence",
  subtitle: "Management Decision Support",
  data_cutoff: "2026-11-22 IST",
  objectives: [{ id: "achieve_break_even", label: "Achieve Break-Even", description: "Break even", recommended_profile: "cfo" }],
  profiles: [{ id: "cfo", label: "CFO — Capital Preservation", description: "Loss protection", weights: { base_cm_after: 0.3, downside_worst_case_cm: 0.25, intervention_feasibility: 0.1, stress_survival: 0.15, geographic_coverage: 0.05, refund_resilience: 0.15 } }],
  criteria: [],
  scopes: { levels: ["overall", "city", "store"], cities: ["Bengaluru", "Gurugram", "Hyderabad", "Mumbai"], stores: [{ store_id: "SBEN01", city: "Bengaluru" }] },
  human_approval_required: true,
  disclosures: ["Not company-wide net profit."],
};

const mockDecision = {
  request_id: "DEC-TEST01",
  generated_at: "2026-12-23T12:00:00Z",
  data_cutoff: "2026-11-22 IST",
  status: "CONDITIONAL_APPROVAL",
  status_label: "Conditional Approval — Pilot Required Before Scale",
  recommended_strategy_id: "fixed_cost_reduction",
  recommended_strategy_label: "Fixed-Cost Reduction",
  recommendation_headline: "Recommend Fixed-Cost Reduction under CFO preferences; human approval required.",
  human_approval_required: true,
  scope_meta: { scope_level: "overall", entity_id: "ALL_NIGHT_STORES", label: "All 4 Markets", refund_scenario: "A" },
  objective_meta: { id: "achieve_break_even", label: "Achieve Break-Even", description: "Break even" },
  profile_meta: { id: "cfo", label: "CFO — Capital Preservation", description: "Loss protection" },
  weights_used: { base_cm_after: 0.3 },
  hard_constraints_applied: {},
  baseline_financials: { cm_after_store: -631513.43, break_even_orders_continuous: 47.22, refund_exposure_gap_inr: 378998.28 },
  explanation: {
    what_happened: "Night delivery posted -₹6,31,513.43 post-fixed CM.",
    why_it_happened: "Fixed costs exceed variable CM at 32.75 orders/sn.",
    why_not_alternatives: "Fee restoration hit illustrative cap.",
    what_must_be_true: ["Confirm actual refund loss."],
    what_could_go_wrong: ["Unobserved fee elasticity."],
    what_would_change_decision: ["Verified refund loss > 40%."],
    what_to_do_next: ["Stop unconditional free delivery."],
  },
  decision_matrix: [
    {
      strategy_id: "fixed_cost_reduction",
      label: "Fixed-Cost Reduction",
      description: "Test fixed cost cuts",
      strategy_type: "Optimizer Archetype",
      eligible: true,
      rank: 1,
      composite_score: 87.4,
      base_cm_after: 0,
      cm_per_order: 0,
      worst_case_cm_inr: -505396.22,
      worst_case_label: "Demand shock",
      stress_viable_count: 2,
      stress_total: 10,
      max_regret_inr: 0,
      mean_regret_inr: 0,
      intervention_pct_rms: 30.64,
      downside_refund_exposure_inr: 378998.28,
      cities_covered: 4,
      order_coverage_pct: 100,
      violations: [],
      criterion_breakdown: { base_cm_after: { label: "Base CM", raw_value: 0, normalized_score: 1, weight: 0.3, weighted_contribution: 0.3, note: "min-max" } },
    },
  ],
  excluded_alternatives: [
    {
      strategy_id: "fee_restoration",
      label: "Delivery-Fee Restoration",
      description: "",
      strategy_type: "Optimizer Archetype",
      eligible: false,
      rank: null,
      composite_score: null,
      base_cm_after: -90948.43,
      cm_per_order: -3.1,
      worst_case_cm_inr: -700000,
      worst_case_label: "Shock",
      stress_viable_count: 0,
      stress_total: 10,
      max_regret_inr: 100000,
      mean_regret_inr: 50000,
      intervention_pct_rms: 159.1,
      downside_refund_exposure_inr: 378998.28,
      cities_covered: 4,
      order_coverage_pct: 100,
      violations: ["Solver infeasibility: short by INR 90,948.43."],
      criterion_breakdown: {},
    },
  ],
  regret_analysis: { method: "Minimax", disclaimer: "Not probabilities.", minimax_regret_strategy_id: "fixed_cost_reduction", minimax_regret_strategy_label: "Fixed-Cost Reduction", strategies: [] },
  driver_analysis: {
    waterfall: [{ id: "g", label: "Gross Goods Margin", amount: 3000000, kind: "base" }],
    fixed_cost_absorption: { status: "PARTIAL_ABSORPTION" },
    local_sensitivities: [{ driver: "orders_per_store_night", label: "Order Density", baseline_value: 32.75, cm_delta_plus_10pct_inr: 142928, cm_delta_minus_10pct_inr: -142928, unit_step_label: "+1 order/sn", cm_delta_unit_step_inr: 43643 }],
    shapley_financial_bridge: { method: "Shapley", is_ml_shap: false, disclaimer: "Non-ML", baseline_cm_inr: -631513, target_cm_inr: 0, total_delta_cm_inr: 631513, reconciliation_error_inr: 0, components: [{ lever: "fixed", label: "Fixed Cost", baseline: 2300, target: 1595, contribution_inr: 631513, share_of_delta_pct: 100 }] },
  },
  counterfactuals: {
    single_lever_break_even: [{ lever: "orders_per_store_night", label: "Order Density Alone", unit: "orders/sn", baseline_value: 32.75, required_value: 47.22, pct_change: 44.18, status: "COMPUTED", feasibility_note: "Lift" }],
    locked_volume_break_even: { status: "FEASIBLE_LOCAL", volume_locked_at_orders_per_sn: 32.75, cm_after_store_inr: 0, intervention_pct_rms: 6.69, infeasibility_reason: null },
    fee_retention_grid: { fee_levels: [15], retention_pcts: [100], disclaimer: "Illustrative only.", rows: [{ delivery_fee_inr: 15, retention_pct: 100, cm_after_store_inr: -500000, is_profitable: false }] },
  },
  risk_summary: {
    register: [{ risk_id: "RSK-01", title: "Refund Ambiguity", category: "Financial", severity: "CRITICAL", evidence_basis: "cost_sheet", exposure_estimate: "₹3.79L", mitigation: "Audit", owner_role: "CFO", reversal_trigger: ">40%" }],
    counts_by_severity: { CRITICAL: 1 },
    minimax_regret_strategy_label: "Fixed-Cost Reduction",
  },
  ranking_sensitivity: { status: "COMPUTED", baseline_winner_label: "Fixed-Cost Reduction", stability_pct: 83.3, is_rank_robust: false, perturbations_tested: 30, reversals_detected: 5, reversal_events: [{ criterion_label: "Coverage", tested_weight_pct: 70, winner_label: "Balanced", winner_score: 80 }], rows: [] },
  market_actions: {
    worst_city_by_total_loss: "Gurugram",
    worst_city_by_cm_per_order: "Hyderabad",
    profitable_stores_count: 1,
    total_stores_count: 16,
    governance_note: "Human approval required.",
    city_actions: [{ city: "Gurugram", orders: 5239, density_per_sn: 23.4, be_orders_continuous: 49.0, cm_after_inr: -265379.95, cm_per_order_inr: -50.65, recommended_action: "DIAGNOSTIC_AND_SELECTIVE_REVIEW", rationale: "Audit" }],
    store_actions: [{ store_id: "SBEN01", city: "Bengaluru", orders: 3000, density_per_sn: 53.6, cm_after_inr: 20000, cm_per_order_inr: 6.67, profitable_night_pct: 70, recommended_action: "ANCHOR_RETAIN_AND_BENCHMARK", rationale: "Benchmark" }],
    portfolio_presets: [{ config_name: "All 16", active_stores_count: 16, cities_covered: 4, order_coverage_pct: 100, portfolio_cm_after_inr: -631513.43, delta_cm_vs_all16_inr: 0 }],
  },
  action_plan: [{ action_id: "ACT-01", phase_window: "Days 0–7", title: "Stop Free Delivery", description: "Pause blanket promo", owner_role: "CFO", approval_required: true, approval_level: "Exec", measurable_exit_gate: "Deactivated" }],
  monitoring_scorecard: [{ metric_id: "MON-01", metric_name: "Weekly CM", scope: "All", current_baseline: "-₹6.3L", data_cutoff: "2026-11-22 IST", green_threshold: ">=0", amber_threshold: "-40k", red_threshold: "<-40k", cadence: "Weekly", owner_role: "CFO", decision_trigger: "2 Red weeks" }],
  reversal_conditions: [{ condition: "Refund loss", threshold: ">40%", effect: "Pause" }],
  evidence_items: [{ evidence_id: "DEC-EV-01", label: "Baseline CM", source: "DuckDB", classification: "VERIFIED_HISTORICAL", value_display: "-₹6,31,513.43", scope: "All 4 Markets", period: "Post-launch" }],
  disclosures: ["Not company-wide net profit."],
};

describe("DecisionIntelligencePage", () => {
  beforeEach(() => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async (input: RequestInfo | URL) => {
        const url = String(input);
        if (url.includes("/decisions/capabilities")) {
          return { ok: true, json: async () => mockCaps };
        }
        if (url.includes("/decisions/analyze")) {
          return { ok: true, json: async () => mockDecision };
        }
        return { ok: true, json: async () => ({ cities: [], stores: [], scenarios: ["A", "B", "C"] }) };
      })
    );
  });

  it("renders executive recommendation, human approval badge, and switches tabs cleanly", async () => {
    wrap(<DecisionIntelligencePage />);
    await waitFor(() => {
      expect(screen.getAllByText(/Fixed-Cost Reduction/i).length).toBeGreaterThan(0);
    });
    expect(screen.getAllByText(/Human Approval Required/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/1\. What Happened/i)).toBeInTheDocument();

    // Switch to Strategy Comparison tab and verify excluded alternatives appear
    fireEvent.click(screen.getByRole("tab", { name: "Strategy Comparison" }));
    await waitFor(() => {
      expect(screen.getByText(/Excluded Alternatives/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Delivery-Fee Restoration/i)).toBeInTheDocument();

    // Switch to Market & Store Actions tab and verify Gurugram vs Hyderabad distinction
    fireEvent.click(screen.getByRole("tab", { name: "Market & Store Actions" }));
    await waitFor(() => {
      expect(screen.getByText(/Regional Loss Distinction/i)).toBeInTheDocument();
    });
    expect(screen.getAllByText(/Gurugram/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/Hyderabad/i).length).toBeGreaterThan(0);

    // Open Evidence Drawer
    fireEvent.click(screen.getByRole("button", { name: /Evidence/i }));
    await waitFor(() => {
      expect(screen.getByText("DEC-EV-01")).toBeInTheDocument();
    });
  });
});
