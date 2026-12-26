import { beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, fireEvent, waitFor } from "@testing-library/react";
import App from "../App";

const mockOverview = {
  meta: { start_date: "2026-09-28", end_date: "2026-11-22", cities: [], refund_scenario: "A", metric_basis: "test" },
  kpis: {
    delivered_orders_16wk: 316981,
    selected_orders: 173726,
    post_launch_net_gmv: 95121024.41,
    post_launch_gross_gmv: 97000000,
    post_launch_refunds: 1878975.59,
    night_orders: 29343,
    day_orders: 144383,
    night_order_share_pct: 16.89,
    night_cm_after_store: -631513.43,
    night_cm_before_store: 1429286.57,
    night_cm_per_order: -21.52,
    night_cm_before_per_order: 48.71,
    night_positive_var_cm_pct: 86.4,
    night_fixed_store_costs: 2060800,
    night_store_nights: 896,
    night_zero_order_nights: 0,
    night_repeat_rate_pct: 85.72,
    night_customers_1plus: 8968,
    night_customers_2plus: 7687,
    orders_per_store_night: 32.75,
    break_even_orders_continuous: 47.22,
    break_even_orders_rounded: 48,
    day_cm_after_store: 14030313.76,
    day_cm_per_order: 97.17,
  },
  night_waterfall: [{ label: "Net Revenue", value: 3000000, type: "start" }],
  weekly_trend: [],
  city_comparison: [
    { city: "Hyderabad", net_gmv_all: 16815852, night_orders: 5061, store_nights: 224, orders_per_store_night: 22.59, night_cm_after_store: -263896.17, night_cm_per_order: -52.14, night_cm_before_per_order: 49.68 },
  ],
};

const mockMarkets = {
  cities: [
    { city: "Gurugram", store_nights: 224, zero_order_nights: 0, orders: 5240, gross_gmv: 2500000, net_gmv: 2450000, refund_amount: 50000, cm_before_a: 250000, fixed_cost: 515200, cm_after: -265379.95, profitable_nights: 20, orders_per_store_night: 23.39, cm_per_order: -50.65, profitable_nights_pct: 8.9, break_even_orders_continuous: 48.2, break_even_orders_per_store_night: 49 },
    { city: "Hyderabad", store_nights: 224, zero_order_nights: 0, orders: 5061, gross_gmv: 2400000, net_gmv: 2350000, refund_amount: 50000, cm_before_a: 251303, fixed_cost: 515200, cm_after: -263896.17, profitable_nights: 18, orders_per_store_night: 22.59, cm_per_order: -52.14, profitable_nights_pct: 8.0, break_even_orders_continuous: 46.3, break_even_orders_per_store_night: 47 },
  ],
  stores: [],
  store_nights: [],
};

const mockFinancials = {
  meta: {},
  selected: { orders: 29343, store_nights: 896, zero_order_nights: 0, gross_gmv: 13940000, refund_amount: 379000, net_gmv: 13561000, discounts: 586000, delivery_fees: 440000, net_revenue_a: 3377000, refund_deduction: 0, net_revenue: 3377000, rider_costs: 1613000, packaging_costs: 205000, variable_costs: 1818000, fixed_store_costs: 2060800, cm_before_store: 1429286.57, cm_after_store: -631513.43, aov_gross_gmv: 475.08, cm_before_per_order: 48.71, cm_after_per_order: -21.52, cm_pct_net_rev: -18.7, orders_per_store_night: 32.75, refund_rate_pct: 2.72, refund_incidence_pct: 3.1, on_time_pct: 80.31, avg_delivered_minutes: 12.1, avg_promised_minutes: 15 },
  night: { orders: 29343, store_nights: 896, zero_order_nights: 0, gross_gmv: 13940000, refund_amount: 379000, net_gmv: 13561000, discounts: 586000, delivery_fees: 440000, net_revenue_a: 3377000, refund_deduction: 0, net_revenue: 3377000, rider_costs: 1613000, packaging_costs: 205000, variable_costs: 1818000, fixed_store_costs: 2060800, cm_before_store: 1429286.57, cm_after_store: -631513.43, aov_gross_gmv: 475.08, cm_before_per_order: 48.71, cm_after_per_order: -21.52, cm_pct_net_rev: -18.7, orders_per_store_night: 32.75, refund_rate_pct: 2.72, refund_incidence_pct: 3.1, on_time_pct: 80.31, avg_delivered_minutes: 12.1, avg_promised_minutes: 15 },
  day: { orders: 144383, store_nights: 0, zero_order_nights: 0, gross_gmv: 83000000, refund_amount: 1500000, net_gmv: 81500000, discounts: 3000000, delivery_fees: 2100000, net_revenue_a: 19700000, refund_deduction: 0, net_revenue: 19700000, rider_costs: 4600000, packaging_costs: 1010000, variable_costs: 5610000, fixed_store_costs: 0, cm_before_store: 14030313.76, cm_after_store: 14030313.76, aov_gross_gmv: 575.3, cm_before_per_order: 97.17, cm_after_per_order: 97.17, cm_pct_net_rev: 71.2, orders_per_store_night: null, refund_rate_pct: 1.81, refund_incidence_pct: 2.0, on_time_pct: 66.58, avg_delivered_minutes: 9.4, avg_promised_minutes: 10 },
  hourly: [],
  refund_sensitivity: [],
  break_even: [],
};

const mockExperiment = {
  scope_fixed: true,
  population: { total_assigned: 42000, control: 20902, free_delivery: 21098, zero_delivered_full: 0, zero_delivered_post_launch: 0, zero_delivered_post_launch_night: 33032, zero_night_control: 16476, zero_night_free_delivery: 16556 },
  random_seed: 42,
  bootstrap_iters: 10000,
  alpha: 0.05,
  unit_economics_per_incremental_order: { fee_foregone_per_incremental_night_order_inr: 168.29, variable_cm_a_change_per_incremental_night_order_inr: -129.0, definition: "ratio" },
  cuped: [],
  city_interaction_tests: {},
  hypothesis_tests: [
    { family: "primary", metric: "post_night_orders", label: "Night Orders / User", test_method: "Welch", n_control: 20902, n_treatment: 21098, control_mean: 0.6501, treatment_mean: 0.7467, abs_diff: 0.0966, rel_lift_pct: 14.85, ci_95_low: 0.067, ci_95_high: 0.126, boot_ci_95_low: 0.067, boot_ci_95_high: 0.126, raw_p_value: 1.66e-10, raw_p_display: "1.66e-10", adj_p_value_holm: null, adj_p_display: null, statistically_significant_0_05: true, business_note: "" },
    { family: "primary", metric: "post_night_cm_before_store_a", label: "Variable CM / User", test_method: "Welch", n_control: 20902, n_treatment: 21098, control_mean: 35.1, treatment_mean: 22.62, abs_diff: -12.48, rel_lift_pct: -35.5, ci_95_low: -14.1, ci_95_high: -10.8, boot_ci_95_low: -14.1, boot_ci_95_high: -10.8, raw_p_value: 5.5e-48, raw_p_display: "5.50e-48", adj_p_value_holm: null, adj_p_display: null, statistically_significant_0_05: true, business_note: "" },
    { family: "secondary", metric: "night_converted", label: "Night Conversion", test_method: "z-test", n_control: 20902, n_treatment: 21098, control_mean: 0.2117, treatment_mean: 0.2153, abs_diff: 0.0035, rel_lift_pct: 1.7, ci_95_low: -0.004, ci_95_high: 0.011, boot_ci_95_low: null, boot_ci_95_high: null, raw_p_value: 0.37, raw_p_display: "0.370", adj_p_value_holm: 0.55, adj_p_display: "0.550", statistically_significant_0_05: false, business_note: "" },
  ],
  integrity_checks: [],
  city_analysis: [],
  incremental_economics: [],
};

const mockMetrics = {
  metrics: [
    {
      id: "night_cm_after_fixed",
      name: "Night Contribution After Fixed Costs",
      category: "Financials",
      definition: "Aggregate night contribution after rider, packaging, and fixed night dark-store costs.",
      formula: "Net Revenue - Variable - Fixed",
      source: "order_unit_economics",
      observation_period: "2026-09-28 to 2026-11-22",
      denominator: "Additive INR",
      refund_scenario_note: "Scenario A official.",
      validation_reference: "BQ-06",
      limitations: "Not company-wide net profit.",
    },
  ],
};

const mockAnswers = {
  scope_fixed: true,
  count: 1,
  answers: [
    {
      question_id: "Q1",
      official_question: "Total delivered orders after cleaning?",
      final_answer: "316,981",
      unit: "orders",
      breakdown: "16 weeks total",
      numerator_denominator: "Count",
      date_scope: "2026-08-03 to 2026-11-22",
      data_source: "orders_delivered_clean",
      sql_file_path: "sql/business_questions/q01_total_delivered_orders.sql",
      sql_query: "SELECT COUNT(*) FROM orders_delivered_clean;",
      calculation_explanation: "Unique non-test delivered orders.",
      business_interpretation: "Baseline order count.",
      validation_status: "PASS",
    },
  ],
};

beforeEach(() => {
  window.history.pushState({}, "", "/");
  globalThis.fetch = vi.fn().mockImplementation((url: string) => {
    if (url.includes("/health"))
      return Promise.resolve({
        ok: true,
        json: () =>
          Promise.resolve({
            status: "ok",
            duckdb_exists: true,
            duckdb_read_only: true,
            analysis_period_start: "2026-08-03",
            analysis_period_end: "2026-11-22",
            raw_files_verified: true,
            data_mode: "historical_snapshot",
          }),
      });
    if (url.includes("/overview")) return Promise.resolve({ ok: true, json: () => Promise.resolve(mockOverview) });
    if (url.includes("/markets")) return Promise.resolve({ ok: true, json: () => Promise.resolve(mockMarkets) });
    if (url.includes("/financials")) return Promise.resolve({ ok: true, json: () => Promise.resolve(mockFinancials) });
    if (url.includes("/experiment")) return Promise.resolve({ ok: true, json: () => Promise.resolve(mockExperiment) });
    if (url.includes("/metrics")) return Promise.resolve({ ok: true, json: () => Promise.resolve(mockMetrics) });
    if (url.includes("/filters"))
      return Promise.resolve({
        ok: true,
        json: () =>
          Promise.resolve({
            min_date: "2026-08-03",
            max_date: "2026-11-22",
            post_launch_start: "2026-09-28",
            cities: ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"],
            stores: [],
            weeks: [
              { week_number: 9, launch_period: "post_launch", start_date: "2026-09-28", end_date: "2026-10-04", label: "Wk 9 (28 Sep–04 Oct) · Post" },
            ],
            experiment_groups: [
              { id: "all", label: "All Arms" },
              { id: "control", label: "Control (INR 25 night fee)" },
              { id: "free_delivery", label: "Free Delivery (INR 0 night fee)" },
            ],
            refund_scenarios: [{ id: "A", label: "Official" }],
          }),
      });
    if (url.includes("/business-answers")) return Promise.resolve({ ok: true, json: () => Promise.resolve(mockAnswers) });
    if (url.includes("/data-quality"))
      return Promise.resolve({
        ok: true,
        json: () =>
          Promise.resolve({
            cleaning_summary: {
              deduplication: { raw_rows: 340249, exact_duplicates_removed: 1133, semantic_duplicates_removed: 2569, raw_utc_timestamp_rows: 102224 },
              exclusions: { exact_duplicate_rows: 1133, semantic_duplicate_rows: 2569, test_orders_unique_rows: 900, cancelled_orders_unique_rows: 8661, total_excluded_audit_rows: 13263 },
              refund_reconciliation: { raw_refund_rows: 10005, unique_refund_transactions: 10005, exact_dup_refund_rows_removed: 0, semantic_dup_refund_rows_removed: 0, total_dup_refund_inflation_prevented_inr: 40235.69, total_refund_amount_inr: 3374553.45, total_gross_gmv_inr: 170000000, total_net_gmv_inr: 166625446.55, crossed_day_night_boundary_count: 0, spilled_past_obs_window_count: 0 },
              delivered_orders: { final_valid_delivered_orders: 316981, utc_converted_rows: 94603, city_standardized_rows: 94796 },
              store_night_calendar: { night_enabled_stores: 16, operating_nights: 56, total_store_nights: 896, zero_order_store_nights: 0, total_fixed_night_store_cost_inr: 2060800 },
            },
            manifest: [],
            cleaning_audit: [],
            dq_issues: [],
            historical_validation_reports: [],
          }),
      });
    if (url.includes("/simulator/baseline"))
      return Promise.resolve({
        ok: true,
        json: () =>
          Promise.resolve({
            baseline_inputs: { orders_per_store_night: 32.75, avg_basket_gmv: 475, avg_delivery_fee: 15, avg_discount_per_order: 20, rider_cost_per_order: 55, packaging_cost_per_order: 7, fixed_cost_per_store_night: 2300, operating_store_nights: 896, refund_rate_pct: 2.72, refund_scenario: "A", gross_margin_rate: 0.22 },
            baseline_result: { total_orders: 29343, gross_gmv: 13940000, refund_gmv: 379000, net_gmv: 13561000, discounts: 586860, delivery_fees: 440145, net_revenue_pre_refund: 3377000, refund_deduction: 0, net_revenue: 3377000, rider_costs: 1613865, packaging_costs: 205401, variable_costs: 1819266, fixed_costs: 2060800, cm_before_store: 1429286.57, cm_after_store: -631513.43, cm_before_per_order: 48.71, cm_after_per_order: -21.52, cm_pct_net_rev: -18.7, break_even_orders_continuous: 47.22, break_even_orders_rounded: 48, break_even_status: "ATTAINABLE", required_basket_gmv: 580, is_profitable: false },
            presets: {},
          }),
      });
    return Promise.resolve({ ok: true, json: () => Promise.resolve({}) });
  }) as unknown as typeof fetch;
});

describe("NightOwl Intelligence Phase 6C institutional UX", () => {
  it("renders Executive Assessment masthead and evidence-driven Decision Queue", async () => {
    render(<App />);
    await waitFor(() =>
      expect(screen.getByText("Demand established. Financial viability remains unproven.")).toBeInTheDocument()
    );
    expect(screen.getByText("−₹6.32 L")).toBeInTheDocument();
    expect(screen.getByText("29,343")).toBeInTheDocument();
    expect(await screen.findByText("Unconditional free delivery policy")).toBeInTheDocument();
  });

  it("opens Evidence Traceability drawer from the Executive Masthead", async () => {
    render(<App />);
    await waitFor(() => expect(screen.getByText("−₹6.32 L")).toBeInTheDocument());
    fireEvent.click(screen.getByLabelText("View evidence for Contribution Deficit"));
    await waitFor(() => expect(screen.getByText("Net Revenue - Variable - Fixed")).toBeInTheDocument());
    fireEvent.click(screen.getByLabelText("Close evidence drawer"));
  });

  it("opens Command Palette via Ctrl+K and navigates to Analytical Research Dossier", async () => {
    render(<App />);
    await waitFor(() => expect(screen.getByText("−₹6.32 L")).toBeInTheDocument());
    fireEvent.keyDown(window, { key: "k", ctrlKey: true });
    await waitFor(() => expect(screen.getByRole("dialog", { name: "Command palette" })).toBeInTheDocument());
    fireEvent.click(screen.getByText("Analytical Research Dossier (Q1–Q12)"));
    await waitFor(() => expect(screen.getByText("316,981")).toBeInTheDocument());
  });

  it("launches Executive Presentation Mode from the header and navigates slides", async () => {
    render(<App />);
    await waitFor(() => expect(screen.getByText("−₹6.32 L")).toBeInTheDocument());
    fireEvent.click(screen.getByText("Guided Briefing"));
    await waitFor(() => expect(screen.getByRole("dialog", { name: "Executive Presentation Mode" })).toBeInTheDocument());
    fireEvent.click(screen.getByText("Next"));
    await waitFor(() => expect(screen.getByText("Fixed-cost absorption drives the night contribution deficit.")).toBeInTheDocument());
    fireEvent.click(screen.getByLabelText("Exit presentation mode"));
  });

  it("applies Week and Experiment Group global filters to backend queries with pro-rata disclosure", async () => {
    render(<App />);
    await waitFor(() => expect(screen.getByText("−₹6.32 L")).toBeInTheDocument());
    fireEvent.change(await screen.findByLabelText("Filter by week"), { target: { value: "9" } });
    fireEvent.change(screen.getByLabelText("Filter by experiment group"), { target: { value: "control" } });
    await waitFor(() =>
      expect(screen.getByText(/Single-arm view \(Control\):/)).toBeInTheDocument()
    );
    const urls = (globalThis.fetch as ReturnType<typeof vi.fn>).mock.calls.map((c) => String(c[0]));
    expect(urls.some((u) => u.includes("/overview?") && u.includes("start_date=2026-09-28") && u.includes("end_date=2026-10-04") && u.includes("experiment_group=control"))).toBe(true);
    expect(urls.some((u) => u.includes("/markets?") && u.includes("experiment_group=control"))).toBe(true);
  });
});
