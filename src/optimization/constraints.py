"""Decision-variable definitions, bounds validation, and baseline/forecast loaders."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd

from src.dashboard.simulator import REFUND_FACTORS, SimulatorInputs


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DUCKDB_PATH = ROOT_DIR / "data" / "processed" / "nightowl.duckdb"
REPORTS_DIR = ROOT_DIR / "reports"

VALID_SCOPES = ("overall", "city", "store")
VALID_BASELINE_MODES = ("historical", "forecast_central", "forecast_downside", "forecast_upside")
VALID_OBJECTIVES = ("break_even", "max_contribution", "min_loss", "min_intervention", "target_contribution")

DEFAULT_VARIABLE_ORDER: tuple[str, ...] = (
    "orders_per_store_night",
    "avg_basket_gmv",
    "avg_delivery_fee",
    "avg_discount_per_order",
    "rider_cost_per_order",
    "packaging_cost_per_order",
    "fixed_cost_per_store_night",
    "operating_store_nights",
    "refund_rate_pct",
)


@dataclass(frozen=True)
class VariableSpec:
    name: str
    label: str
    unit: str
    min_allowed: float
    max_allowed: float | None
    scale_floor: float
    is_integer: bool
    default_weight: float
    interpretation: str


VARIABLE_SPECS: dict[str, VariableSpec] = {
    "orders_per_store_night": VariableSpec(
        name="orders_per_store_night",
        label="Orders per Store-Night",
        unit="orders/sn",
        min_allowed=0.0,
        max_allowed=500.0,
        scale_floor=1.0,
        is_integer=False,
        default_weight=1.0,
        interpretation="Illustrative demand scenario assumption (not directly controllable without customer response).",
    ),
    "avg_basket_gmv": VariableSpec(
        name="avg_basket_gmv",
        label="Average Basket GMV",
        unit="INR/order",
        min_allowed=0.0,
        max_allowed=5000.0,
        scale_floor=100.0,
        is_integer=False,
        default_weight=1.0,
        interpretation="Illustrative gross basket assumption prior to discounts and refunds.",
    ),
    "avg_delivery_fee": VariableSpec(
        name="avg_delivery_fee",
        label="Average Delivery Fee",
        unit="INR/order",
        min_allowed=0.0,
        max_allowed=200.0,
        scale_floor=25.0,
        is_integer=False,
        default_weight=1.2,
        interpretation="Policy fee realization; changing fee assumes NO unverified demand elasticity.",
    ),
    "avg_discount_per_order": VariableSpec(
        name="avg_discount_per_order",
        label="Average Discount",
        unit="INR/order",
        min_allowed=0.0,
        max_allowed=500.0,
        scale_floor=10.0,
        is_integer=False,
        default_weight=1.0,
        interpretation="Promotional discount per delivered order (reduces net goods revenue at 22% margin).",
    ),
    "rider_cost_per_order": VariableSpec(
        name="rider_cost_per_order",
        label="Rider Cost per Order",
        unit="INR/order",
        min_allowed=0.0,
        max_allowed=300.0,
        scale_floor=10.0,
        is_integer=False,
        default_weight=1.3,
        interpretation="Night last-mile fulfillment cost (observed baseline INR 58.00/order across 00:00-04:00 IST).",
    ),
    "packaging_cost_per_order": VariableSpec(
        name="packaging_cost_per_order",
        label="Packaging Cost per Order",
        unit="INR/order",
        min_allowed=0.0,
        max_allowed=100.0,
        scale_floor=7.0,
        is_integer=False,
        default_weight=1.5,
        interpretation="Official cost-sheet packaging expense (baseline INR 7.00/order; typically contractually sticky).",
    ),
    "fixed_cost_per_store_night": VariableSpec(
        name="fixed_cost_per_store_night",
        label="Fixed Cost per Store-Night",
        unit="INR/sn",
        min_allowed=0.0,
        max_allowed=20000.0,
        scale_floor=500.0,
        is_integer=False,
        default_weight=1.4,
        interpretation="Dark-store operating cost per eligible night (baseline INR 2,300/sn; avoidability not verified).",
    ),
    "operating_store_nights": VariableSpec(
        name="operating_store_nights",
        label="Operating Store-Nights",
        unit="store-nights",
        min_allowed=1.0,
        max_allowed=2000.0,
        scale_floor=1.0,
        is_integer=True,
        default_weight=2.0,
        interpretation="Integer count of eligible operating store-nights in the evaluated horizon.",
    ),
    "refund_rate_pct": VariableSpec(
        name="refund_rate_pct",
        label="Refund Rate (% of Gross GMV)",
        unit="%",
        min_allowed=0.0,
        max_allowed=100.0,
        scale_floor=1.0,
        is_integer=False,
        default_weight=1.5,
        interpretation="Refunded GMV divided by gross GMV (active financial impact depends on Scenario A/B/C).",
    ),
}


@dataclass(frozen=True)
class VariableBound:
    name: str
    baseline: float
    lower: float
    upper: float
    locked: bool = False
    weight: float = 1.0


def build_default_bounds(baseline: SimulatorInputs, lock_non_primary: bool = True) -> dict[str, VariableBound]:
    """Create illustrative default scenario bounds (explicitly NOT verified operational limits)."""
    sn = int(baseline.operating_store_nights)
    return {
        "orders_per_store_night": VariableBound(
            name="orders_per_store_night",
            baseline=float(baseline.orders_per_store_night),
            lower=round(max(0.0, baseline.orders_per_store_night * 0.70), 4),
            upper=round(max(1.0, baseline.orders_per_store_night * 1.60), 4),
            locked=False,
            weight=VARIABLE_SPECS["orders_per_store_night"].default_weight,
        ),
        "avg_basket_gmv": VariableBound(
            name="avg_basket_gmv",
            baseline=float(baseline.avg_basket_gmv),
            lower=round(max(0.0, baseline.avg_basket_gmv * 0.85), 4),
            upper=round(baseline.avg_basket_gmv * 1.25, 4),
            locked=False,
            weight=VARIABLE_SPECS["avg_basket_gmv"].default_weight,
        ),
        "avg_delivery_fee": VariableBound(
            name="avg_delivery_fee",
            baseline=float(baseline.avg_delivery_fee),
            lower=0.0,
            upper=30.0,
            locked=False,
            weight=VARIABLE_SPECS["avg_delivery_fee"].default_weight,
        ),
        "avg_discount_per_order": VariableBound(
            name="avg_discount_per_order",
            baseline=float(baseline.avg_discount_per_order),
            lower=0.0,
            upper=round(max(baseline.avg_discount_per_order * 1.50, 25.0), 4),
            locked=False,
            weight=VARIABLE_SPECS["avg_discount_per_order"].default_weight,
        ),
        "rider_cost_per_order": VariableBound(
            name="rider_cost_per_order",
            baseline=float(baseline.rider_cost_per_order),
            lower=round(max(0.0, baseline.rider_cost_per_order * 0.75), 4),
            upper=round(baseline.rider_cost_per_order * 1.25, 4),
            locked=False,
            weight=VARIABLE_SPECS["rider_cost_per_order"].default_weight,
        ),
        "packaging_cost_per_order": VariableBound(
            name="packaging_cost_per_order",
            baseline=float(baseline.packaging_cost_per_order),
            lower=round(max(0.0, baseline.packaging_cost_per_order * 0.75), 4),
            upper=round(baseline.packaging_cost_per_order * 1.30, 4),
            locked=lock_non_primary,
            weight=VARIABLE_SPECS["packaging_cost_per_order"].default_weight,
        ),
        "fixed_cost_per_store_night": VariableBound(
            name="fixed_cost_per_store_night",
            baseline=float(baseline.fixed_cost_per_store_night),
            lower=round(max(0.0, baseline.fixed_cost_per_store_night * 0.65), 4),
            upper=round(baseline.fixed_cost_per_store_night * 1.20, 4),
            locked=False,
            weight=VARIABLE_SPECS["fixed_cost_per_store_night"].default_weight,
        ),
        "operating_store_nights": VariableBound(
            name="operating_store_nights",
            baseline=float(sn),
            lower=float(sn),
            upper=float(sn),
            locked=True,
            weight=VARIABLE_SPECS["operating_store_nights"].default_weight,
        ),
        "refund_rate_pct": VariableBound(
            name="refund_rate_pct",
            baseline=float(baseline.refund_rate_pct),
            lower=round(max(0.0, baseline.refund_rate_pct * 0.50), 4),
            upper=round(min(100.0, max(baseline.refund_rate_pct * 1.50, 5.0)), 4),
            locked=lock_non_primary,
            weight=VARIABLE_SPECS["refund_rate_pct"].default_weight,
        ),
    }


def validate_variable_bounds(bounds: dict[str, VariableBound]) -> list[str]:
    """Validate all variable bounds; returns list of error messages (empty if valid)."""
    errors: list[str] = []
    for name in DEFAULT_VARIABLE_ORDER:
        if name not in bounds:
            errors.append(f"Missing variable bound: {name}")
            continue
        b = bounds[name]
        spec = VARIABLE_SPECS[name]
        if b.lower > b.upper:
            errors.append(f"{name}: lower bound ({b.lower}) exceeds upper bound ({b.upper})")
        if b.lower < spec.min_allowed:
            errors.append(f"{name}: lower bound ({b.lower}) < allowed minimum ({spec.min_allowed})")
        if spec.max_allowed is not None and b.upper > spec.max_allowed:
            errors.append(f"{name}: upper bound ({b.upper}) > allowed maximum ({spec.max_allowed})")
        if b.weight < 0.0:
            errors.append(f"{name}: intervention weight ({b.weight}) must be non-negative")
        if b.locked and not (b.lower - 1e-6 <= b.baseline <= b.upper + 1e-6):
            # Locked variables are always fixed at baseline; warn only if baseline invalid
            if b.baseline < spec.min_allowed:
                errors.append(f"{name}: locked baseline ({b.baseline}) < allowed minimum ({spec.min_allowed})")
        if spec.is_integer:
            if b.lower < 1.0:
                errors.append(f"{name}: integer store-nights must be >= 1")
            if not b.locked and int(round(b.upper)) < int(round(b.lower)):
                errors.append(f"{name}: integer range contains no valid integer")
    return errors


def _agg_df_to_inputs(df: pd.DataFrame, refund_scenario: str = "A") -> dict[str, Any]:
    sn = int(len(df))
    orders = float(df["delivered_orders"].sum())
    gross_gmv = float(df["gross_gmv"].sum())
    discounts = float(df["discounts"].sum())
    fees = float(df["delivery_fees"].sum())
    refunds = float(df["refund_amount"].sum())
    rider = float(df["rider_costs"].sum())
    pkg = float(df["packaging_costs"].sum())
    fixed = float(df["fixed_store_cost"].sum())

    if orders > 0:
        avg_basket = gross_gmv / orders
        avg_disc = discounts / orders
        avg_fee = fees / orders
        avg_rider = rider / orders
        avg_pkg = pkg / orders
    else:
        avg_basket = avg_disc = avg_fee = 0.0
        avg_rider = 58.0
        avg_pkg = 7.0

    refund_pct = (100.0 * refunds / gross_gmv) if gross_gmv > 0 else 0.0
    fixed_per_sn = (fixed / sn) if sn > 0 else 2300.0
    density = (orders / sn) if sn > 0 else 0.0

    sim_in = SimulatorInputs(
        orders_per_store_night=density,
        avg_basket_gmv=avg_basket,
        avg_delivery_fee=avg_fee,
        avg_discount_per_order=avg_disc,
        rider_cost_per_order=avg_rider,
        packaging_cost_per_order=avg_pkg,
        fixed_cost_per_store_night=fixed_per_sn,
        operating_store_nights=sn,
        refund_rate_pct=refund_pct,
        refund_scenario=refund_scenario,
        gross_margin_rate=0.22,
    )
    return {
        "inputs": sim_in,
        "observed_orders": orders,
        "observed_store_nights": sn,
        "observed_cm_pre_a": float(df["contribution_before_store_a"].sum()),
        "observed_cm_post_a": float(df["contribution_after_store_a"].sum()),
        "observed_cm_post_b": float(df["contribution_after_store_b"].sum()),
        "observed_cm_post_c": float(df["contribution_after_store_c"].sum()),
        "observed_refund_amount": refunds,
    }


def load_baseline_context(duckdb_path: Path = DUCKDB_PATH) -> dict[str, Any]:
    """Load exact unrounded historical baselines, Phase 8A forecasts, and Phase 4 experiment summary."""
    from api.services import aggregate_store

    if aggregate_store.active_data_mode() == "aggregate_snapshot":
        panel, fc_fin = aggregate_store.get_optimizer_frames()
    else:
        con = duckdb.connect(str(duckdb_path), read_only=True)
        try:
            panel = con.execute("""
                SELECT store_id, city, CAST(night_date AS DATE) AS night_date,
                       delivered_orders, gross_gmv, discounts, delivery_fees,
                       refund_amount, rider_costs, packaging_costs, fixed_store_cost,
                       contribution_before_store_a, contribution_after_store_a,
                       contribution_after_store_b, contribution_after_store_c
                FROM store_night_profitability
                ORDER BY city, store_id, night_date
            """).df()

            # Check forecast tables exist
            tbls = {r[0] for r in con.execute("SHOW TABLES").fetchall()}
            fc_fin = None
            if "forecast_financial_outlook" in tbls:
                fc_fin = con.execute("""
                    SELECT level, entity_id, city, horizon_days, refund_scenario,
                           operating_store_nights, forecast_density_per_sn,
                           forecast_lo80_density, forecast_hi80_density,
                           forecast_orders_total, cm_after_fixed_inr, risk_classification
                    FROM forecast_financial_outlook
                    WHERE refund_scenario = 'A'
                """).df()
        finally:
            con.close()

    overall = _agg_df_to_inputs(panel)
    cities: dict[str, dict[str, Any]] = {}
    for city, g in panel.groupby("city", sort=True):
        cities[str(city)] = _agg_df_to_inputs(g)

    stores: dict[str, dict[str, Any]] = {}
    store_city_map: dict[str, str] = {}
    for sid, g in panel.groupby("store_id", sort=True):
        stores[str(sid)] = _agg_df_to_inputs(g)
        store_city_map[str(sid)] = str(g["city"].iloc[0])

    # Load validated experiment evidence (never fabricated!)
    exp_path = REPORTS_DIR / "experiment_summary.json"
    experiment_evidence: dict[str, Any] = {}
    if exp_path.exists():
        raw_exp = json.loads(exp_path.read_text(encoding="utf-8"))
        tests_by_metric = {t["metric"]: t for t in raw_exp.get("hypothesis_tests", [])}
        experiment_evidence = {
            "source_file": "reports/experiment_summary.json",
            "population": raw_exp.get("population", {}),
            "key_tests": {
                k: tests_by_metric[k]
                for k in (
                    "post_night_orders",
                    "post_night_cm_before_store_a",
                    "night_converted",
                    "post_day_orders",
                    "post_night_delivery_fees",
                    "post_night_refund_amount",
                )
                if k in tests_by_metric
            },
            "unit_economics_per_incremental_order": raw_exp.get("unit_economics_per_incremental_order", {}),
            "caveats": [
                "Original randomization mechanism is undocumented — causal interpretation is conditional on assignment validity.",
                "Two-arm experiment (INR 0 vs. INR 25 night delivery fee) CANNOT identify a full demand elasticity curve.",
                "Restoring INR 25 does NOT guarantee retention of free-delivery demand volume.",
                "Conversion difference (+0.35 pp, p_adj = 0.5503) is not statistically significant — does not prove zero effect.",
            ],
        }

    fc_summary_path = REPORTS_DIR / "forecasting_summary.json"
    forecast_meta: dict[str, Any] = {}
    if fc_summary_path.exists():
        raw_fc = json.loads(fc_summary_path.read_text(encoding="utf-8"))
        forecast_meta = {
            "data_origin": raw_fc.get("data_origin"),
            "selected_model": raw_fc.get("selected_model"),
            "selected_model_label": raw_fc.get("selected_model_label"),
            "holdout_7d_wape_pct": raw_fc.get("holdout_7d", {}).get("wape_pct"),
            "holdout_coverage_80_pct": raw_fc.get("holdout_coverage_80_pct"),
            "interval_note": raw_fc.get("split_metadata", {}).get("interval_method"),
            "historical_origin_notice": "Forecasts originate from 2026-11-22 IST (not a live operational feed). Pricing changes are NOT baked into historical-demand forecasts.",
        }

    return {
        "panel": panel,
        "overall": overall,
        "cities": cities,
        "stores": stores,
        "store_city_map": store_city_map,
        "forecast_outlook_df": fc_fin,
        "forecast_meta": forecast_meta,
        "experiment_evidence": experiment_evidence,
    }


def resolve_scope_baseline(
    ctx: dict[str, Any],
    scope_level: str = "overall",
    entity_id: str | None = None,
    baseline_mode: str = "historical",
    forecast_horizon: int = 7,
    refund_scenario: str = "A",
) -> tuple[SimulatorInputs, dict[str, Any]]:
    """Resolve unrounded baseline SimulatorInputs for requested scope & baseline mode."""
    if scope_level not in VALID_SCOPES:
        raise ValueError(f"Unsupported scope_level: {scope_level}")
    if baseline_mode not in VALID_BASELINE_MODES:
        raise ValueError(f"Unsupported baseline_mode: {baseline_mode}")
    if refund_scenario not in REFUND_FACTORS:
        raise ValueError(f"Unsupported refund_scenario: {refund_scenario}")
    if forecast_horizon not in (7, 14):
        raise ValueError(f"forecast_horizon must be 7 or 14, got {forecast_horizon}")

    if scope_level == "overall":
        rec = ctx["overall"]
        resolved_entity = "ALL_NIGHT_STORES"
        label = "All 4 Markets (16 Night-Enabled Stores)"
    elif scope_level == "city":
        if not entity_id or entity_id not in ctx["cities"]:
            raise KeyError(f"Unknown city entity_id: {entity_id}")
        rec = ctx["cities"][entity_id]
        resolved_entity = entity_id
        label = f"{entity_id} (4 Night-Enabled Stores)"
    else:
        if not entity_id or entity_id not in ctx["stores"]:
            raise KeyError(f"Unknown store entity_id: {entity_id}")
        rec = ctx["stores"][entity_id]
        resolved_entity = entity_id
        label = f"{entity_id} ({ctx['store_city_map'][entity_id]})"

    base_in: SimulatorInputs = rec["inputs"]
    meta: dict[str, Any] = {
        "scope_level": scope_level,
        "entity_id": resolved_entity,
        "label": label,
        "baseline_mode": baseline_mode,
        "refund_scenario": refund_scenario,
        "historical_orders": rec["observed_orders"],
        "historical_store_nights": rec["observed_store_nights"],
        "historical_cm_post_a": rec["observed_cm_post_a"],
        "is_forecast_baseline": baseline_mode != "historical",
    }

    if baseline_mode == "historical":
        resolved = SimulatorInputs(**{**base_in.__dict__, "refund_scenario": refund_scenario})
        return resolved, meta

    fc_df: pd.DataFrame | None = ctx.get("forecast_outlook_df")
    if fc_df is None or fc_df.empty:
        raise FileNotFoundError("Phase 8A forecast tables missing. Run `python -m src.forecasting.pipeline` first.")

    row = fc_df[
        (fc_df["level"] == scope_level)
        & (fc_df["entity_id"] == resolved_entity)
        & (fc_df["horizon_days"] == forecast_horizon)
    ]
    if row.empty:
        raise KeyError(f"Forecast row not found for {scope_level}/{resolved_entity}/{forecast_horizon}d")
    r = row.iloc[0]

    if baseline_mode == "forecast_central":
        fc_density = float(r["forecast_density_per_sn"])
    elif baseline_mode == "forecast_downside":
        fc_density = float(r["forecast_lo80_density"])
    else:
        fc_density = float(r["forecast_hi80_density"])

    resolved = SimulatorInputs(
        **{
            **base_in.__dict__,
            "orders_per_store_night": max(0.0, fc_density),
            "operating_store_nights": int(r["operating_store_nights"]),
            "refund_scenario": refund_scenario,
        }
    )
    meta.update({
        "forecast_horizon": forecast_horizon,
        "forecast_origin": ctx.get("forecast_meta", {}).get("data_origin", "2026-11-22"),
        "forecast_model": ctx.get("forecast_meta", {}).get("selected_model", "gbr_pooled"),
        "forecast_risk_classification": str(r["risk_classification"]),
        "forecast_density_used": round(fc_density, 4),
        "interval_note": ctx.get("forecast_meta", {}).get("interval_note", ""),
    })
    return resolved, meta
