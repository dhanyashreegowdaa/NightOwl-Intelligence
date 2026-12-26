export type RefundScenario = "A" | "B" | "C";
export type DayNightBand = "all" | "night" | "day";
export type ExperimentGroup = "all" | "control" | "free_delivery";

export interface WeekOption {
  week_number: number;
  launch_period: string;
  start_date: string;
  end_date: string;
  label: string;
}

export interface GlobalFilters {
  startDate: string;
  endDate: string;
  weekNumber: number | null;
  cities: string[];
  stores: string[];
  scenario: RefundScenario;
  experimentGroup: ExperimentGroup;
}

export interface HealthResponse {
  status: string;
  duckdb_exists: boolean;
  duckdb_read_only: boolean;
  analysis_period_start: string;
  analysis_period_end: string;
  raw_files_verified: boolean;
  data_mode: string;
  aggregate_snapshot_exists?: boolean;
  duckdb_active?: boolean;
  disclosures?: string[];
}

export interface StoreOption {
  store_id: string;
  city: string;
  night_enabled: boolean;
}

export interface FilterOptionsResponse {
  min_date: string;
  max_date: string;
  post_launch_start: string;
  cities: string[];
  stores: StoreOption[];
  weeks?: WeekOption[];
  experiment_groups?: { id: ExperimentGroup; label: string }[];
  refund_scenarios: { id: RefundScenario; label: string }[];
}

export interface WaterfallStep {
  label: string;
  value: number;
  type: "start" | "delta" | "subtotal" | "total";
}

export interface OverviewResponse {
  meta: {
    start_date: string;
    end_date: string;
    cities: string[];
    refund_scenario: RefundScenario;
    metric_basis: string;
  };
  kpis: {
    delivered_orders_16wk: number;
    selected_orders: number;
    post_launch_net_gmv: number;
    post_launch_gross_gmv: number;
    post_launch_refunds: number;
    night_orders: number;
    day_orders: number;
    night_order_share_pct: number | null;
    night_cm_after_store: number;
    night_cm_before_store: number;
    night_cm_per_order: number | null;
    night_cm_before_per_order: number | null;
    night_positive_var_cm_pct: number | null;
    night_fixed_store_costs: number;
    night_store_nights: number;
    night_zero_order_nights: number;
    night_repeat_rate_pct: number | null;
    night_customers_1plus: number;
    night_customers_2plus: number;
    orders_per_store_night: number | null;
    break_even_orders_continuous: number | null;
    break_even_orders_rounded: number | null;
    day_cm_after_store: number;
    day_cm_per_order: number | null;
  };
  night_waterfall: WaterfallStep[];
  weekly_trend: {
    week_number: number;
    launch_period: string;
    day_night_band: string;
    orders: number;
    week_start: string;
    week_end: string;
  }[];
  city_comparison: {
    city: string;
    net_gmv_all: number;
    night_orders: number;
    store_nights: number;
    orders_per_store_night: number | null;
    night_cm_after_store: number;
    night_cm_per_order: number | null;
    night_cm_before_per_order: number | null;
  }[];
}

export interface FinancialSlice {
  orders: number;
  store_nights: number;
  zero_order_nights: number;
  gross_gmv: number;
  refund_amount: number;
  net_gmv: number;
  discounts: number;
  delivery_fees: number;
  net_revenue_a: number;
  refund_deduction: number;
  net_revenue: number;
  rider_costs: number;
  packaging_costs: number;
  variable_costs: number;
  fixed_store_costs: number;
  cm_before_store: number;
  cm_after_store: number;
  aov_gross_gmv: number | null;
  cm_before_per_order: number | null;
  cm_after_per_order: number | null;
  cm_pct_net_rev: number | null;
  orders_per_store_night: number | null;
  refund_rate_pct: number | null;
  refund_incidence_pct: number | null;
  on_time_pct: number | null;
  avg_delivered_minutes: number | null;
  avg_promised_minutes: number | null;
}

export interface FinancialsResponse {
  meta: Record<string, unknown>;
  selected: FinancialSlice;
  night: FinancialSlice;
  day: FinancialSlice;
  hourly: {
    order_hour: number;
    day_night_band: string;
    rider_cost_per_order: number;
    orders: number;
    gross_gmv: number;
    net_revenue: number;
    rider_costs: number;
    packaging_costs: number;
    allocated_store_costs: number;
    cm_after_store: number;
    cm_per_order: number | null;
  }[];
  refund_sensitivity: {
    segment: string;
    day_night_band: string;
    scenario: string;
    delivered_orders: number;
    net_revenue: number;
    total_cm_after_store: number;
    cm_per_order_after_store: number;
    cm_pct_net_rev: number;
    is_profitable: boolean;
  }[];
  break_even: {
    level_type: string;
    entity_id: string;
    city: string;
    store_nights: number;
    total_night_orders: number;
    avg_orders_per_store_night: number;
    avg_cm_before_store_per_order_a: number;
    avg_cm_after_store_per_order_a: number;
    break_even_orders_continuous: number | null;
    pct_volume_increase_continuous: number | null;
    break_even_orders_per_store_night: number | null;
    pct_volume_increase_rounded: number | null;
    break_even_avg_basket_value_inr: number | null;
    avg_basket_value_gross_gmv: number;
    break_even_status: string;
  }[];
}

export interface MarketsResponse {
  cities: {
    city: string;
    store_nights: number;
    zero_order_nights: number;
    orders: number;
    gross_gmv: number;
    net_gmv: number;
    refund_amount: number;
    cm_before_a: number;
    fixed_cost: number;
    cm_after: number;
    profitable_nights: number;
    orders_per_store_night: number | null;
    cm_per_order: number | null;
    profitable_nights_pct: number | null;
    break_even_orders_continuous: number | null;
    break_even_orders_per_store_night: number | null;
  }[];
  stores: {
    store_id: string;
    city: string;
    store_nights: number;
    zero_order_nights: number;
    orders: number;
    gross_gmv: number;
    net_gmv: number;
    refund_amount: number;
    cm_before_a: number;
    fixed_cost: number;
    cm_after: number;
    profitable_nights: number;
    orders_per_store_night: number | null;
    cm_per_order: number | null;
    profitable_nights_pct: number | null;
    break_even_orders_continuous: number | null;
    break_even_orders_per_store_night: number | null;
    break_even_avg_basket_value_inr: number | null;
  }[];
  store_nights: {
    store_id: string;
    city: string;
    night_date: string;
    delivered_orders: number;
    has_zero_orders: boolean;
    cm_after_store: number;
    is_profitable: boolean;
  }[];
}

export interface OperationsResponse {
  customer_summary: {
    unique_night_customers: number;
    one_time_customers: number;
    repeat_customers: number;
    repeat_rate_pct: number | null;
  };
  night_ops: FinancialSlice;
  day_ops: FinancialSlice;
  order_frequency: { bucket: string; sort_key: number; customers: number }[];
  hourly_demand: {
    order_hour: number;
    day_night_band: string;
    orders: number;
    avg_delivered_minutes: number;
    avg_promised_minutes: number;
  }[];
  city_ops: {
    city: string;
    day_night_band: string;
    orders: number;
    avg_promised_minutes: number;
    avg_delivered_minutes: number;
    on_time_pct: number;
    refund_gmv_pct: number;
    refund_incidence_pct: number;
  }[];
}

export interface HypothesisRow {
  family: string;
  metric: string;
  label: string;
  test_method: string;
  n_control: number;
  n_treatment: number;
  control_mean: number;
  treatment_mean: number;
  abs_diff: number;
  rel_lift_pct: number | null;
  ci_95_low: number;
  ci_95_high: number;
  boot_ci_95_low: number | null;
  boot_ci_95_high: number | null;
  raw_p_value: number;
  raw_p_display: string;
  adj_p_value_holm: number | null;
  adj_p_display: string | null;
  statistically_significant_0_05: boolean | null;
  business_note: string;
  city?: string;
}

export interface ExperimentResponse {
  scope_fixed: boolean;
  population: {
    total_assigned: number;
    control: number;
    free_delivery: number;
    zero_delivered_full: number;
    zero_delivered_post_launch: number;
    zero_delivered_post_launch_night: number;
    zero_night_control: number;
    zero_night_free_delivery: number;
  };
  random_seed: number;
  bootstrap_iters: number;
  alpha: number;
  unit_economics_per_incremental_order: {
    fee_foregone_per_incremental_night_order_inr: number | null;
    variable_cm_a_change_per_incremental_night_order_inr: number | null;
    definition: string;
  };
  cuped: {
    outcome: string;
    pre_treatment_covariate: string;
    unadjusted_diff: number;
    unadjusted_se: number;
    cuped_adjusted_diff: number;
    cuped_adjusted_se: number;
    cuped_adjusted_p_value: number;
    variance_reduction_pct: number;
  }[];
  city_interaction_tests: Record<
    string,
    { wald_chi2_hc3: number; df: number; p_value: number; significant_heterogeneity_0_05: boolean }
  >;
  hypothesis_tests: HypothesisRow[];
  integrity_checks: {
    check_name: string;
    category: string;
    control_value: string;
    treatment_value: string;
    metric_or_smd: string;
    p_value: number | null;
    status: string;
    notes: string;
  }[];
  city_analysis: HypothesisRow[];
  incremental_economics: {
    population_label: string;
    population_size: number;
    metric: string;
    per_assigned_user_diff: number;
    projected_total_diff: number;
    projected_ci_95_low: number;
    projected_ci_95_high: number;
  }[];
}

export interface SimulatorInputsPayload {
  orders_per_store_night: number;
  avg_basket_gmv: number;
  avg_delivery_fee: number;
  avg_discount_per_order: number;
  rider_cost_per_order: number;
  packaging_cost_per_order: number;
  fixed_cost_per_store_night: number;
  operating_store_nights: number;
  refund_rate_pct: number;
  refund_scenario: RefundScenario;
  gross_margin_rate: number;
}

export interface SimulatorResultPayload {
  total_orders: number;
  gross_gmv: number;
  refund_gmv: number;
  net_gmv: number;
  discounts: number;
  delivery_fees: number;
  net_revenue_pre_refund: number;
  refund_deduction: number;
  net_revenue: number;
  rider_costs: number;
  packaging_costs: number;
  variable_costs: number;
  fixed_costs: number;
  cm_before_store: number;
  cm_after_store: number;
  cm_before_per_order: number;
  cm_after_per_order: number | null;
  cm_pct_net_rev: number | null;
  break_even_orders_continuous: number | null;
  break_even_orders_rounded: number | null;
  break_even_status: string;
  required_basket_gmv: number | null;
  is_profitable: boolean;
}

export interface SimulatorBaselineResponse {
  baseline_inputs: SimulatorInputsPayload;
  baseline_result: SimulatorResultPayload;
  presets: Record<string, SimulatorInputsPayload>;
}

export interface SimulatorRunResponse {
  inputs: SimulatorInputsPayload;
  result: SimulatorResultPayload;
  delta_vs_baseline: {
    cm_after_store: number;
    cm_before_store: number;
    net_revenue: number;
    total_orders: number;
  };
  heatmap: {
    orders_axis: number[];
    basket_axis: number[];
    basket_labels: string[];
    values: number[][];
  };
}

export interface BusinessAnswer {
  question_id: string;
  official_question: string;
  final_answer: string;
  unit: string;
  breakdown: string;
  numerator_denominator: string;
  date_scope: string;
  data_source: string;
  sql_file_path: string;
  sql_query: string;
  calculation_explanation: string;
  business_interpretation: string;
  validation_status: string;
}

export interface DataQualityResponse {
  cleaning_summary: {
    deduplication: {
      raw_rows: number;
      exact_duplicates_removed: number;
      semantic_duplicates_removed: number;
      raw_utc_timestamp_rows: number;
    };
    exclusions: {
      exact_duplicate_rows: number;
      semantic_duplicate_rows: number;
      test_orders_unique_rows: number;
      cancelled_orders_unique_rows: number;
      total_excluded_audit_rows: number;
    };
    refund_reconciliation: {
      raw_refund_rows: number;
      unique_refund_transactions: number;
      exact_dup_refund_rows_removed: number;
      semantic_dup_refund_rows_removed: number;
      total_dup_refund_inflation_prevented_inr: number;
      total_refund_amount_inr: number;
      total_gross_gmv_inr: number;
      total_net_gmv_inr: number;
      crossed_day_night_boundary_count: number;
      spilled_past_obs_window_count: number;
    };
    delivered_orders: {
      final_valid_delivered_orders: number;
      utc_converted_rows: number;
      city_standardized_rows: number;
    };
    store_night_calendar: {
      night_enabled_stores: number;
      operating_nights: number;
      total_store_nights: number;
      zero_order_store_nights: number;
      total_fixed_night_store_cost_inr: number;
    };
  };
  manifest: { file: string; sha256_prefix: string; verified_at_cleaning: boolean }[];
  cleaning_audit: {
    step_order: number;
    stage: string;
    category: string;
    row_delta: number;
    running_total: number;
    disposition: string;
    notes: string;
  }[];
  dq_issues: {
    issue_id: string;
    table: string;
    category: string;
    severity: string;
    issue_summary: string;
    affected_rows: number;
    pct_of_table: number;
    overlap_notes: string;
  }[];
  historical_validation_reports: { report: string; summary: string; all_passed: boolean }[];
}

export interface MetricEvidence {
  id: string;
  name: string;
  category: string;
  definition: string;
  formula: string;
  source: string;
  observation_period: string;
  denominator: string;
  refund_scenario_note: string;
  validation_reference: string;
  limitations: string;
}

// ── Phase 8A: Predictive Demand Intelligence ─────────────────────────────────

export type RiskClassification =
  | "ABOVE_BREAK_EVEN"
  | "OVERLAPS_BREAK_EVEN"
  | "BELOW_BREAK_EVEN"
  | "INSUFFICIENT_EVIDENCE";

export interface ForecastModelMeta {
  label: string;
  family: string;
  description: string;
}

export interface ForecastSplitMeta {
  validation_window: string;
  holdout_window: string;
  cutoff_date: string;
  n_validation_nights: number;
  n_holdout_nights: number;
  interval_method: string;
}

export interface ForecastOverviewResponse {
  pipeline_status: string;
  random_seed: number;
  data_origin: string;
  historical_rows: number;
  historical_stores: number;
  historical_nights: number;
  historical_total_orders: number;
  selected_model: string;
  selected_model_label: string;
  selected_model_family: string;
  selected_model_description: string;
  selection_criterion: string;
  split_metadata: ForecastSplitMeta;
  holdout_coverage_80_pct: number;
  holdout_coverage_95_pct: number;
  validation_7d: { mae: number; rmse: number; wape_pct: number; bias: number };
  holdout_7d: { mae: number; rmse: number; wape_pct: number; bias: number };
  holdout_14d: { mae: number; rmse: number; wape_pct: number; bias: number };
  city_holdout_7d: Record<string, { n: number; mae: number; rmse: number; wape_pct: number; bias: number }>;
  forecast_7d_overall_a: ForecastFinancialRow;
  forecast_14d_overall_a: ForecastFinancialRow;
  model_metadata: Record<string, ForecastModelMeta>;
  limitations: string[];
  available_cities: string[];
  available_stores: { store_id: string; city: string }[];
}

export interface ForecastDemandResponse {
  level: "overall" | "city" | "store";
  entity_id: string;
  city: string;
  horizon_days: 7 | 14;
  store_count: number;
  origin_date: string;
  model_name: string;
  is_historical_origin: boolean;
  interval_note: string;
  be_orders_continuous_per_sn: number | null;
  be_orders_rounded_per_sn: number | null;
  be_orders_total_per_night: number | null;
  historical: {
    night_date: string;
    orders: number;
    density_per_store_night: number;
  }[];
  forecast: {
    night_date: string;
    step: number;
    y_pred: number;
    lo_80: number;
    hi_80: number;
    lo_95: number;
    hi_95: number;
    density_per_store_night: number;
    density_lo_80: number;
    density_hi_80: number;
  }[];
}

export interface ForecastModelComparisonRow {
  model_name: string;
  label: string;
  family: string;
  description: string;
  split: "validation" | "holdout";
  horizon_days: 1 | 7 | 14;
  eval_windows: number;
  n: number;
  mae: number;
  rmse: number;
  wape_pct: number | null;
  bias: number;
  wape_improvement_vs_mean_pct: number | null;
}

export interface ForecastModelsResponse {
  selected_model: string;
  selected_model_label: string;
  selection_criterion: string;
  split_metadata: ForecastSplitMeta;
  holdout_coverage_80_pct: number;
  holdout_coverage_95_pct: number;
  models: ForecastModelComparisonRow[];
  model_metadata: Record<string, ForecastModelMeta>;
}

export interface ForecastBacktestResponse {
  model_name: string;
  split: "validation" | "holdout";
  horizon_days: 1 | 7 | 14;
  city: string;
  metrics: {
    n: number;
    mae: number | null;
    rmse: number | null;
    wape_pct: number | null;
    bias: number | null;
  };
  daily_series: {
    night_date: string;
    y_true: number;
    y_pred: number;
    residual: number;
    eval_windows: number;
  }[];
  city_breakdown: {
    city: string;
    n: number;
    mae: number;
    rmse: number;
    wape_pct: number | null;
    bias: number;
  }[];
}

export interface ForecastFinancialRow {
  level: "overall" | "city" | "store";
  entity_id: string;
  city: string;
  horizon_days: 7 | 14;
  refund_scenario: RefundScenario;
  operating_store_nights: number;
  hist_density_per_sn: number;
  forecast_density_per_sn: number;
  forecast_lo80_density: number;
  forecast_hi80_density: number;
  forecast_orders_total: number;
  gross_gmv_inr: number;
  net_revenue_inr: number;
  variable_costs_inr: number;
  fixed_costs_inr: number;
  cm_before_fixed_inr: number;
  cm_after_fixed_inr: number;
  cm_per_order_inr: number | null;
  be_orders_continuous: number | null;
  be_orders_rounded: number | null;
  density_gap_to_be: number | null;
  risk_classification: RiskClassification;
}

export interface ForecastFinancialOutlookResponse {
  horizon_days: 7 | 14;
  refund_scenario: RefundScenario;
  city_filter: string;
  overall: ForecastFinancialRow | null;
  cities: ForecastFinancialRow[];
  stores: ForecastFinancialRow[];
  scenario_comparison: ForecastFinancialRow[];
  notes: string[];
}

// ── Phase 8B: Strategic Profitability Optimizer ──────────────────────────────

export type OptimizerScopeLevel = "overall" | "city" | "store";
export type OptimizerBaselineMode =
  | "historical"
  | "forecast_central"
  | "forecast_downside"
  | "forecast_upside";
export type OptimizerObjective =
  | "break_even"
  | "max_contribution"
  | "min_loss"
  | "min_intervention"
  | "target_contribution";

export interface OptimizerVariableBound {
  name: string;
  label: string;
  unit: string;
  baseline: number;
  lower: number;
  upper: number;
  locked: boolean;
  weight: number;
  is_integer: boolean;
  min_allowed: number;
  max_allowed: number | null;
  interpretation: string;
}

export interface OptimizerObjectiveMeta {
  id: OptimizerObjective;
  label: string;
  math_formula: string;
  description: string;
}

export interface OptimizerExperimentTest {
  metric: string;
  label: string;
  control_mean: number;
  treatment_mean: number;
  abs_diff: number;
  rel_lift_pct: number | null;
  ci_95_low: number;
  ci_95_high: number;
  raw_p_display: string;
  adj_p_display: string | null;
  statistically_significant_0_05: boolean | null;
  business_note: string;
}

export interface OptimizerBaselineResponse {
  meta: {
    scope_level: OptimizerScopeLevel;
    entity_id: string;
    label: string;
    baseline_mode: OptimizerBaselineMode;
    refund_scenario: RefundScenario;
    historical_orders: number;
    historical_store_nights: number;
    historical_cm_post_a: number;
    is_forecast_baseline: boolean;
    forecast_horizon?: number;
    forecast_origin?: string;
    forecast_model?: string;
    forecast_risk_classification?: string;
    forecast_density_used?: number;
    interval_note?: string;
  };
  bounds: OptimizerVariableBound[];
  objectives: OptimizerObjectiveMeta[];
  scopes: {
    levels: OptimizerScopeLevel[];
    cities: string[];
    stores: { store_id: string; city: string }[];
  };
  baseline_modes: OptimizerBaselineMode[];
  experiment_evidence: {
    source_file?: string;
    population?: Record<string, number>;
    key_tests?: Record<string, OptimizerExperimentTest>;
    caveats?: string[];
  };
  forecast_meta: {
    data_origin?: string;
    selected_model?: string;
    selected_model_label?: string;
    holdout_7d_wape_pct?: number;
    holdout_coverage_80_pct?: number;
    interval_note?: string;
    historical_origin_notice?: string;
  };
  disclosures: string[];
}

export interface OptimizerChangeRow {
  label: string;
  unit: string;
  baseline: number;
  value: number;
  abs_change: number;
  pct_change: number | null;
  normalized_change: number;
  locked: boolean;
  weight: number;
}

export interface OptimizerCandidateEval {
  values: Record<string, number>;
  financials: SimulatorResultPayload;
  scenarios: Record<"A" | "B" | "C", number>;
  downside_refund_exposure_inr: number;
  intervention_score: number;
  intervention_pct_rms: number;
  changes: Record<string, OptimizerChangeRow>;
}

export interface OptimizerBindingConstraint {
  variable: string;
  label: string;
  type: string;
  value: number;
  limit: number;
}

export interface OptimizerStrategyRow {
  strategy_id: string;
  label: string;
  description: string;
  status: string;
  feasible: boolean;
  cm_after_store: number | null;
  cm_before_store: number | null;
  cm_per_order: number | null;
  delta_cm_after_inr: number | null;
  intervention_score: number | null;
  intervention_pct_rms: number | null;
  downside_refund_exposure_inr: number | null;
  values: Record<string, number> | null;
  changes: Record<string, OptimizerChangeRow> | null;
  binding_constraints: OptimizerBindingConstraint[];
  infeasibility_reason: string | null;
  scenarios: Record<"A" | "B" | "C", number> | null;
}

export interface OptimizerParetoPoint {
  id: string;
  label: string;
  cm_after_store: number;
  cm_per_order: number | null;
  intervention_score: number;
  intervention_pct_rms: number;
  downside_refund_exposure_inr: number;
  cm_scenario_c: number;
  is_profitable: boolean;
  is_pareto: boolean;
  values: Record<string, number>;
  changes: Record<string, OptimizerChangeRow>;
}

export interface OptimizerStressSuite {
  strategy_id: string;
  label: string;
  classification:
    | "STRESS_TESTED_FEASIBLE"
    | "BASE_CASE_FEASIBLE"
    | "INFEASIBLE"
    | "INSUFFICIENT_EVIDENCE";
  scenarios_viable_count: number;
  scenarios_total: number;
  worst_case_label: string;
  worst_case_cm_inr: number;
  disclaimer: string;
  results: {
    stress_id: string;
    label: string;
    is_core: boolean;
    refund_scenario: string;
    orders_total: number;
    cm_after_store: number;
    cm_per_order: number | null;
    viable: boolean;
  }[];
}

export interface OptimizerSolveResponse {
  meta: OptimizerBaselineResponse["meta"];
  solution: {
    status: "FEASIBLE_LOCAL" | "INFEASIBLE" | "INVALID_INPUT";
    objective: OptimizerObjective;
    objective_label: string;
    objective_formula: string;
    objective_value: number;
    target_contribution_inr: number | null;
    refund_scenario: RefundScenario;
    solver_method: string;
    starts_evaluated: number;
    starts_converged: number;
    optimality_note: string;
    baseline: OptimizerCandidateEval;
    best_solution: OptimizerCandidateEval | null;
    delta_cm_after_inr: number;
    binding_constraints: OptimizerBindingConstraint[];
    infeasibility_reason: string | null;
  };
  strategies: OptimizerStrategyRow[];
  pareto: {
    total_evaluated: number;
    frontier_count: number;
    objectives: string[];
    method_note: string;
    frontier: OptimizerParetoPoint[];
    dominated_sample: OptimizerParetoPoint[];
  } | null;
  stress_test: OptimizerStressSuite | null;
  experiment_evidence: OptimizerBaselineResponse["experiment_evidence"];
  forecast_meta: OptimizerBaselineResponse["forecast_meta"];
}

export interface OptimizerPortfolioConfig {
  config_name: string;
  refund_scenario: RefundScenario;
  active_stores_count: number;
  paused_stores_count: number;
  active_store_ids: string[];
  paused_store_ids: string[];
  avoidable_fixed_cost_pct: number;
  demand_transfer_pct: number;
  max_orders_per_store_night_capacity: number | null;
  baseline_cm_after_inr: number;
  retained_orders: number;
  paused_orders_original: number;
  transferred_orders: number;
  capacity_clipped_orders: number;
  lost_orders: number;
  avoided_fixed_cost_inr: number;
  unavoidable_paused_fixed_inr: number;
  retained_fixed_cost_inr: number;
  lost_variable_cm_inr: number;
  portfolio_cm_before_inr: number;
  portfolio_cm_after_inr: number;
  delta_cm_vs_all16_inr: number;
  cities_covered: number;
  cities_total: number;
  order_coverage_pct: number;
  limitations: string[];
}

export interface OptimizerPortfolioResponse {
  presets: OptimizerPortfolioConfig[];
  custom: OptimizerPortfolioConfig | null;
}

// ── Phase 8C: Evidence-Grounded AI Financial Research Intelligence ───────────

export type EvidenceClassification =
  | "VERIFIED_HISTORICAL"
  | "OBSERVED_EXPERIMENT"
  | "FORECAST_ESTIMATE"
  | "CONDITIONAL_SCENARIO"
  | "LOCAL_OPTIMIZATION"
  | "INSUFFICIENT_EVIDENCE";

export interface ResearchScope {
  city: string | null;
  store_id: string | null;
  start_date: string;
  end_date: string;
  refund_scenario: RefundScenario;
  horizon_days: number;
}

export interface ResearchEvidenceRecord {
  evidence_id: string;
  source_type: string;
  source_name: string;
  source_version: string;
  source_location: string;
  metric_id: string | null;
  metric_value: number | string | null;
  unit: string | null;
  scope: string;
  observation_period: string;
  refund_scenario: string | null;
  numerator: number | null;
  denominator: number | null;
  formula: string | null;
  executed_query_or_tool: string;
  limitations: string | null;
  generated_at: string;
}

export interface ResearchClaimItem {
  claim_id: string;
  label: string;
  metric_id: string;
  value: number | string | null;
  display_value: string;
  unit: string | null;
  scope: string;
  period: string;
  scenario: string | null;
  evidence_ids: string[];
  interpretation_type: EvidenceClassification;
  verified: boolean;
  verification_note: string | null;
}

export interface ResearchChartSpec {
  chart_id: string;
  chart_type: "bar_h" | "bar_v" | "line" | "waterfall" | "scatter" | "heatmap" | "ci_forest";
  title: string;
  subtitle: string;
  unit: string;
  scope: string;
  period: string;
  scenario: string;
  x_label: string;
  y_label: string;
  categories: string[];
  series: Record<string, unknown>[];
  reference_lines: { y?: number; x?: string; label?: string }[];
  table_data: Record<string, unknown>[];
  evidence_ids: string[];
}

export interface ResearchResponse {
  request_id: string;
  question: string;
  intent: string;
  status: "COMPLETED" | "CLARIFICATION_NEEDED" | "UNSUPPORTED" | "BLOCKED_UNSAFE";
  provider_mode: "AI-assisted research" | "Local analytical mode" | "Provider unavailable — local fallback";
  classification: EvidenceClassification;
  scope: ResearchScope;
  direct_answer: string;
  executive_assessment: string;
  key_findings: ResearchClaimItem[];
  charts: ResearchChartSpec[];
  tables: { title: string; rows: Record<string, unknown>[] }[];
  evidence: ResearchEvidenceRecord[];
  business_implications: string[];
  limitations: string[];
  suggested_follow_ups: string[];
  execution: {
    request_id: string;
    provider_mode: string;
    provider_name: string;
    model_name: string | null;
    intent: string;
    tools_called: {
      tool_name: string;
      arguments: Record<string, unknown>;
      duration_ms: number;
      status: string;
      error_message?: string | null;
    }[];
    total_tool_calls: number;
    total_duration_ms: number;
    data_version: string;
    sql_mode: string;
    warnings: string[];
  };
  exported_markdown: string | null;
}

export interface ResearchCapabilitiesResponse {
  feature_name: string;
  subtitle: string;
  data_version: string;
  provider: {
    provider: string;
    provider_mode: string;
    model: string | null;
    credentials_configured: boolean;
    live_provider_verification: string;
    note: string;
  };
  sql_policy: string;
  tools: { name: string; description: string; evidence_source: string }[];
  starter_count: number;
}

// ── Phase 8D: Explainable Decision Intelligence ──────────────────────────────

export type DecisionProfileId = "cfo" | "coo" | "growth" | "balanced";

export interface DecisionCapabilitiesResponse {
  feature_name: string;
  subtitle: string;
  data_cutoff: string;
  objectives: { id: string; label: string; description: string; recommended_profile: string }[];
  profiles: { id: DecisionProfileId; label: string; description: string; weights: Record<string, number> }[];
  criteria: { id: string; label: string; unit: string; direction: string; description: string }[];
  scopes: {
    levels: ("overall" | "city" | "store")[];
    cities: string[];
    stores: { store_id: string; city: string }[];
  };
  human_approval_required: boolean;
  disclosures: string[];
}

export interface DecisionMatrixRow {
  strategy_id: string;
  label: string;
  description: string;
  strategy_type: string;
  eligible: boolean;
  rank: number | null;
  composite_score: number | null;
  base_cm_after: number | null;
  cm_per_order: number | null;
  worst_case_cm_inr: number | null;
  worst_case_label: string | null;
  stress_viable_count: number | null;
  stress_total: number;
  max_regret_inr: number | null;
  mean_regret_inr: number | null;
  intervention_pct_rms: number | null;
  downside_refund_exposure_inr: number | null;
  cities_covered: number | null;
  order_coverage_pct: number | null;
  violations: string[];
  criterion_breakdown: Record<
    string,
    { label: string; raw_value: number | null; normalized_score: number | null; weight: number; weighted_contribution: number; note: string }
  >;
}

export interface DecisionResponse {
  request_id: string;
  generated_at: string;
  data_cutoff: string;
  status: string;
  status_label: string;
  recommended_strategy_id: string | null;
  recommended_strategy_label: string;
  recommendation_headline: string;
  human_approval_required: boolean;
  scope_meta: { scope_level: string; entity_id: string; label: string; refund_scenario: RefundScenario };
  objective_meta: { id: string; label: string; description: string };
  profile_meta: { id: DecisionProfileId; label: string; description: string };
  weights_used: Record<string, number>;
  hard_constraints_applied: Record<string, unknown>;
  baseline_financials: Record<string, number | string | boolean | null>;
  explanation: {
    what_happened: string;
    why_it_happened: string;
    why_not_alternatives: string;
    what_must_be_true: string[];
    what_could_go_wrong: string[];
    what_would_change_decision: string[];
    what_to_do_next: string[];
  };
  decision_matrix: DecisionMatrixRow[];
  excluded_alternatives: DecisionMatrixRow[];
  regret_analysis: {
    method: string;
    disclaimer: string;
    minimax_regret_strategy_id: string | null;
    minimax_regret_strategy_label: string | null;
    strategies: {
      strategy_id: string;
      label: string;
      classification: string;
      scenarios_viable_count: number;
      scenarios_total: number;
      worst_case_cm_inr: number;
      max_regret_inr: number;
      mean_regret_inr: number;
      max_regret_scenario: string;
      regret_by_scenario: Record<string, number>;
      stress_results: { stress_id: string; label: string; cm_after_store: number; viable: boolean }[];
    }[];
  };
  driver_analysis: {
    waterfall: { id: string; label: string; amount: number; kind: string }[];
    fixed_cost_absorption: Record<string, number | string | null>;
    local_sensitivities: {
      driver: string;
      label: string;
      baseline_value: number;
      cm_delta_plus_10pct_inr: number;
      cm_delta_minus_10pct_inr: number;
      unit_step_label: string;
      cm_delta_unit_step_inr: number;
    }[];
    shapley_financial_bridge: {
      method: string;
      is_ml_shap: boolean;
      disclaimer: string;
      baseline_cm_inr: number;
      target_cm_inr: number;
      total_delta_cm_inr: number;
      reconciliation_error_inr: number;
      components: { lever: string; label: string; baseline: number; target: number; contribution_inr: number; share_of_delta_pct: number }[];
    } | null;
    forecast_permutation_importance?: {
      status: string;
      method?: string;
      evaluation_window?: string;
      disclaimer?: string;
      features: { feature: string; mae_increase_mean: number; mae_increase_std: number }[];
    };
  } | null;
  counterfactuals: {
    single_lever_break_even: {
      lever: string;
      label: string;
      unit: string;
      baseline_value: number;
      required_value: number | null;
      pct_change: number | null;
      status: string;
      feasibility_note: string;
    }[];
    locked_volume_break_even: {
      status: string;
      volume_locked_at_orders_per_sn: number;
      cm_after_store_inr: number | null;
      intervention_pct_rms: number | null;
      infeasibility_reason: string | null;
    };
    fee_retention_grid: {
      fee_levels: number[];
      retention_pcts: number[];
      disclaimer: string;
      rows: { delivery_fee_inr: number; retention_pct: number; cm_after_store_inr: number; is_profitable: boolean }[];
    };
  };
  risk_summary: {
    register: {
      risk_id: string;
      title: string;
      category: string;
      severity: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
      evidence_basis: string;
      exposure_estimate: string;
      mitigation: string;
      owner_role: string;
      reversal_trigger: string;
    }[];
    counts_by_severity: Record<string, number>;
    minimax_regret_strategy_label: string | null;
  };
  ranking_sensitivity: {
    status: string;
    baseline_winner_label: string | null;
    stability_pct?: number;
    is_rank_robust: boolean;
    perturbations_tested: number;
    reversals_detected: number;
    reversal_events: { criterion_label: string; tested_weight_pct: number; winner_label: string; winner_score: number }[];
    rows: { criterion_label: string; tested_weight_pct: number; winner_label: string; winner_score: number; rank_changed: boolean }[];
  } | null;
  market_actions: {
    worst_city_by_total_loss: string | null;
    worst_city_by_cm_per_order: string | null;
    profitable_stores_count: number;
    total_stores_count: number;
    governance_note: string;
    city_actions: { city: string; orders: number; density_per_sn: number; be_orders_continuous: number | null; cm_after_inr: number; cm_per_order_inr: number | null; recommended_action: string; rationale: string }[];
    store_actions: { store_id: string; city: string; orders: number; density_per_sn: number; cm_after_inr: number; cm_per_order_inr: number | null; profitable_night_pct: number; recommended_action: string; rationale: string }[];
    portfolio_presets: { config_name: string; active_stores_count: number; cities_covered: number; order_coverage_pct: number; portfolio_cm_after_inr: number; delta_cm_vs_all16_inr: number }[];
  };
  action_plan: {
    action_id: string;
    phase_window: string;
    title: string;
    description: string;
    owner_role: string;
    approval_required: boolean;
    approval_level: string;
    measurable_exit_gate: string;
  }[];
  monitoring_scorecard: {
    metric_id: string;
    metric_name: string;
    scope: string;
    current_baseline: string;
    data_cutoff: string;
    green_threshold: string;
    amber_threshold: string;
    red_threshold: string;
    cadence: string;
    owner_role: string;
    decision_trigger: string;
  }[];
  reversal_conditions: { condition: string; threshold: string; effect: string }[];
  evidence_items: { evidence_id: string; label: string; source: string; classification: string; value_display: string; scope: string; period: string; note?: string | null }[];
  disclosures: string[];
}
