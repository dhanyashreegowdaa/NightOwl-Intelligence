"""Conditional store-portfolio evaluator with avoidable-cost & demand-transfer assumptions."""

from __future__ import annotations

from typing import Any

import pandas as pd

from src.dashboard.simulator import REFUND_FACTORS


def evaluate_portfolio(
    panel: pd.DataFrame,
    active_store_ids: list[str],
    avoidable_fixed_cost_pct: float = 70.0,
    demand_transfer_pct: float = 0.0,
    refund_scenario: str = "A",
    max_orders_per_store_night_capacity: float | None = None,
    config_name: str = "Custom Portfolio",
) -> dict[str, Any]:
    """Evaluate a conditional operating configuration across the 16 night-enabled stores.

    Never assumes fixed costs are 100% avoidable or demand transfers automatically.
    This is strategic scenario analysis, NOT an automatic store-closure directive.
    """
    if refund_scenario not in REFUND_FACTORS:
        raise ValueError(f"Unsupported refund_scenario: {refund_scenario}")
    if not (0.0 <= avoidable_fixed_cost_pct <= 100.0):
        raise ValueError("avoidable_fixed_cost_pct must be between 0 and 100")
    if not (0.0 <= demand_transfer_pct <= 100.0):
        raise ValueError("demand_transfer_pct must be between 0 and 100")
    if max_orders_per_store_night_capacity is not None and max_orders_per_store_night_capacity <= 0.0:
        raise ValueError("max_orders_per_store_night_capacity must be positive if specified")

    refund_col = {
        "A": "contribution_after_store_a",
        "B": "contribution_after_store_b",
        "C": "contribution_after_store_c",
    }[refund_scenario]
    rf = REFUND_FACTORS[refund_scenario]

    store_agg = (
        panel.groupby(["store_id", "city"], as_index=False)
        .agg(
            store_nights=("night_date", "count"),
            orders=("delivered_orders", "sum"),
            gross_gmv=("gross_gmv", "sum"),
            discounts=("discounts", "sum"),
            delivery_fees=("delivery_fees", "sum"),
            refunds=("refund_amount", "sum"),
            rider_costs=("rider_costs", "sum"),
            packaging_costs=("packaging_costs", "sum"),
            fixed_cost=("fixed_store_cost", "sum"),
            cm_after_obs=(refund_col, "sum"),
        )
    )
    store_agg["net_rev"] = (
        0.22 * (store_agg["gross_gmv"] - store_agg["discounts"])
        + store_agg["delivery_fees"]
        - rf * store_agg["refunds"]
    )
    store_agg["cm_before"] = store_agg["net_rev"] - (store_agg["rider_costs"] + store_agg["packaging_costs"])
    store_agg["cm_before_per_order"] = store_agg.apply(
        lambda r: (r["cm_before"] / r["orders"]) if r["orders"] > 0 else 0.0, axis=1
    )

    all_ids = set(store_agg["store_id"].tolist())
    active_set = set(active_store_ids)
    unknown = active_set - all_ids
    if unknown:
        raise KeyError(f"Unknown night-enabled store_ids: {sorted(unknown)}")

    base_total_orders = float(store_agg["orders"].sum())
    base_total_fixed = float(store_agg["fixed_cost"].sum())
    base_total_cm_before = float(store_agg["cm_before"].sum())
    base_total_cm_after = base_total_cm_before - base_total_fixed

    active_df = store_agg[store_agg["store_id"].isin(active_set)].copy()
    paused_df = store_agg[~store_agg["store_id"].isin(active_set)].copy()

    # Demand transfer can ONLY occur within the same city when another store remains active
    kept_orders = float(active_df["orders"].sum())
    paused_orders = float(paused_df["orders"].sum())
    transferred_orders = 0.0
    transferred_cm_before = 0.0
    capacity_clipped_orders = 0.0

    for city, pg in paused_df.groupby("city"):
        city_active = active_df[active_df["city"] == city]
        if city_active.empty:
            continue
        raw_transfer = float(pg["orders"].sum()) * (demand_transfer_pct / 100.0)
        if max_orders_per_store_night_capacity is not None:
            headroom = max(
                0.0,
                float((max_orders_per_store_night_capacity * city_active["store_nights"] - city_active["orders"]).clip(lower=0.0).sum()),
            )
            eff_transfer = min(raw_transfer, headroom)
            capacity_clipped_orders += max(0.0, raw_transfer - eff_transfer)
        else:
            eff_transfer = raw_transfer

        w_cm_po = float(pg["cm_before"].sum() / pg["orders"].sum()) if pg["orders"].sum() > 0 else 0.0
        transferred_orders += eff_transfer
        transferred_cm_before += eff_transfer * w_cm_po

    lost_orders = max(0.0, paused_orders - transferred_orders)
    avoided_fixed = float(paused_df["fixed_cost"].sum()) * (avoidable_fixed_cost_pct / 100.0)
    unavoidable_paused_fixed = float(paused_df["fixed_cost"].sum()) - avoided_fixed
    retained_fixed = float(active_df["fixed_cost"].sum()) + unavoidable_paused_fixed

    lost_cm_before_gross = float(paused_df["cm_before"].sum())
    net_lost_cm_before = lost_cm_before_gross - transferred_cm_before

    port_cm_before = float(active_df["cm_before"].sum()) + transferred_cm_before
    port_cm_after = port_cm_before - retained_fixed
    delta_vs_all16 = port_cm_after - base_total_cm_after

    cities_total = int(store_agg["city"].nunique())
    cities_covered = int(active_df["city"].nunique()) if not active_df.empty else 0
    order_cov_pct = (100.0 * (kept_orders + transferred_orders) / base_total_orders) if base_total_orders > 0 else 0.0

    return {
        "config_name": config_name,
        "refund_scenario": refund_scenario,
        "active_stores_count": int(len(active_df)),
        "paused_stores_count": int(len(paused_df)),
        "active_store_ids": sorted(active_df["store_id"].tolist()),
        "paused_store_ids": sorted(paused_df["store_id"].tolist()),
        "avoidable_fixed_cost_pct": avoidable_fixed_cost_pct,
        "demand_transfer_pct": demand_transfer_pct,
        "max_orders_per_store_night_capacity": max_orders_per_store_night_capacity,
        "baseline_cm_after_inr": round(base_total_cm_after, 2),
        "retained_orders": round(kept_orders, 1),
        "paused_orders_original": round(paused_orders, 1),
        "transferred_orders": round(transferred_orders, 1),
        "capacity_clipped_orders": round(capacity_clipped_orders, 1),
        "lost_orders": round(lost_orders, 1),
        "avoided_fixed_cost_inr": round(avoided_fixed, 2),
        "unavoidable_paused_fixed_inr": round(unavoidable_paused_fixed, 2),
        "retained_fixed_cost_inr": round(retained_fixed, 2),
        "lost_variable_cm_inr": round(net_lost_cm_before, 2),
        "portfolio_cm_before_inr": round(port_cm_before, 2),
        "portfolio_cm_after_inr": round(port_cm_after, 2),
        "delta_cm_vs_all16_inr": round(delta_vs_all16, 2),
        "cities_covered": cities_covered,
        "cities_total": cities_total,
        "order_coverage_pct": round(order_cov_pct, 2),
        "limitations": [
            "Avoidable fixed-cost % and same-city demand transfer % are illustrative management assumptions, not verified contractual or customer-behavior estimates.",
            "Inter-store geographic distances, catchment overlaps, and kitchen/rider capacity limits are unavailable in the dataset.",
            "Conditional scenario analysis only — NOT an automatic store-closure directive.",
        ],
    }


def run_preset_portfolios(
    panel: pd.DataFrame,
    avoidable_fixed_cost_pct: float = 70.0,
    demand_transfer_pct: float = 0.0,
    refund_scenario: str = "A",
    max_orders_per_store_night_capacity: float | None = None,
) -> list[dict[str, Any]]:
    """Compare 5 standard operating configurations side by side."""
    all_ids = sorted(panel["store_id"].unique().tolist())
    ben_ids = sorted(panel[panel["city"] == "Bengaluru"]["store_id"].unique().tolist())
    mum_ids = sorted(panel[panel["city"] == "Mumbai"]["store_id"].unique().tolist())
    gur_ids = sorted(panel[panel["city"] == "Gurugram"]["store_id"].unique().tolist())
    hyd_ids = sorted(panel[panel["city"] == "Hyderabad"]["store_id"].unique().tolist())

    presets = [
        ("All 16 Night-Enabled Stores (Status Quo)", all_ids),
        ("Selective Hubs (All Ben + Mum + 1 Gur + 1 Hyd = 10)", ben_ids + mum_ids + gur_ids[:1] + hyd_ids[:1]),
        ("Core Metro Only (Bengaluru + Mumbai = 8)", ben_ids + mum_ids),
        ("Bengaluru Only (4 Stores)", ben_ids),
        ("Contribution-Positive Stores Only (SBEN01 = 1)", ["SBEN01"]),
    ]
    return [
        evaluate_portfolio(
            panel=panel,
            active_store_ids=sids,
            avoidable_fixed_cost_pct=avoidable_fixed_cost_pct,
            demand_transfer_pct=demand_transfer_pct,
            refund_scenario=refund_scenario,
            max_orders_per_store_night_capacity=max_orders_per_store_night_capacity,
            config_name=name,
        )
        for name, sids in presets
    ]
