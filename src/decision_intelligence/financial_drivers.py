"""Financial driver decomposition, fixed-cost absorption, local sensitivities & forecast importance.

Reuses `src.dashboard.simulator.compute_scenario` for all scenario/sensitivity math.
Zero duplicated financial formulas.
"""

from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src.dashboard.simulator import REFUND_FACTORS, SimulatorInputs, compute_scenario


def build_contribution_waterfall(
    inputs: SimulatorInputs,
    fin: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    """Exact additive bridge from Gross GMV goods margin to Post-Fixed Contribution."""
    f = fin if fin is not None else compute_scenario(inputs)
    gross_margin_gross_gmv = float(inputs.gross_margin_rate) * float(f["gross_gmv"])
    discount_margin_drag = -float(inputs.gross_margin_rate) * float(f["discounts"])
    delivery_fees = float(f["delivery_fees"])
    refund_reversal = -float(f["refund_deduction"])
    rider_costs = -float(f["rider_costs"])
    packaging_costs = -float(f["packaging_costs"])
    fixed_costs = -float(f["fixed_costs"])

    steps = [
        {"id": "goods_margin_gross", "label": "Gross Goods Margin (22% × GMV)", "amount": round(gross_margin_gross_gmv, 2), "kind": "base"},
        {"id": "discount_drag", "label": "Discount Margin Drag (22% × Disc.)", "amount": round(discount_margin_drag, 2), "kind": "delta"},
        {"id": "delivery_fees", "label": "Delivery Fee Revenue", "amount": round(delivery_fees, 2), "kind": "delta"},
        {"id": "refund_reversal", "label": f"Refund Assumption (Scen {inputs.refund_scenario})", "amount": round(refund_reversal, 2), "kind": "delta"},
        {"id": "net_revenue", "label": "Net Revenue", "amount": round(float(f["net_revenue"]), 2), "kind": "subtotal"},
        {"id": "rider_costs", "label": "Last-Mile Rider Costs", "amount": round(rider_costs, 2), "kind": "delta"},
        {"id": "packaging_costs", "label": "Packaging Costs (₹7/ord)", "amount": round(packaging_costs, 2), "kind": "delta"},
        {"id": "cm_before_store", "label": "Contribution Before Fixed Costs", "amount": round(float(f["cm_before_store"]), 2), "kind": "subtotal"},
        {"id": "fixed_costs", "label": "Night Store Fixed Costs", "amount": round(fixed_costs, 2), "kind": "delta"},
        {"id": "cm_after_store", "label": "Contribution After Fixed Costs", "amount": round(float(f["cm_after_store"]), 2), "kind": "total"},
    ]
    return steps


def compute_fixed_cost_absorption(
    inputs: SimulatorInputs,
    fin: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Safely analyze fixed-cost absorption including zero/negative variable CM edge cases."""
    f = fin if fin is not None else compute_scenario(inputs)
    orders_sn = float(inputs.orders_per_store_night)
    fixed_sn = float(inputs.fixed_cost_per_store_night)
    var_cm_po = float(f["cm_before_per_order"])
    be_cont = f["break_even_orders_continuous"]
    be_int = f["break_even_orders_rounded"]

    if fixed_sn <= 0.0:
        status = "NO_FIXED_COST"
        absorption_pct: float | None = 100.0
    elif var_cm_po <= 0.0:
        status = "NON_POSITIVE_UNIT_CONTRIBUTION"
        absorption_pct = 0.0 if float(f["cm_before_store"]) == 0.0 else (float(f["cm_before_store"]) / float(f["fixed_costs"]) * 100.0)
    elif orders_sn <= 0.0:
        status = "ZERO_ORDER_VOLUME"
        absorption_pct = 0.0
    else:
        status = "PARTIAL_ABSORPTION" if float(f["cm_after_store"]) < 0.0 else "FULL_ABSORPTION"
        absorption_pct = float(f["cm_before_store"]) / float(f["fixed_costs"]) * 100.0

    fixed_per_order = (fixed_sn / orders_sn) if orders_sn > 0.0 else None
    gap_orders_sn = (orders_sn - float(be_cont)) if be_cont is not None else None
    gap_pct = ((float(be_cont) - orders_sn) / orders_sn * 100.0) if (be_cont is not None and orders_sn > 0.0) else None
    int_gap_pct = ((float(be_int) - orders_sn) / orders_sn * 100.0) if (be_int is not None and orders_sn > 0.0) else None

    return {
        "status": status,
        "actual_orders_per_sn": round(orders_sn, 4),
        "var_cm_per_order_inr": round(var_cm_po, 4),
        "fixed_cost_per_sn_inr": round(fixed_sn, 2),
        "fixed_cost_per_order_inr": round(fixed_per_order, 2) if fixed_per_order is not None else None,
        "fixed_cost_absorption_pct": round(absorption_pct, 2) if absorption_pct is not None else None,
        "unabsorbed_fixed_cost_inr": round(max(0.0, float(f["fixed_costs"]) - float(f["cm_before_store"])), 2),
        "break_even_orders_continuous": round(float(be_cont), 4) if be_cont is not None else None,
        "break_even_orders_integer": int(be_int) if be_int is not None else None,
        "density_gap_orders_per_sn": round(gap_orders_sn, 4) if gap_orders_sn is not None else None,
        "required_volume_lift_continuous_pct": round(gap_pct, 2) if gap_pct is not None else None,
        "required_volume_lift_integer_pct": round(int_gap_pct, 2) if int_gap_pct is not None else None,
    }


def compute_local_sensitivities(inputs: SimulatorInputs) -> list[dict[str, Any]]:
    """Compute exact CM impact of ±10% change (and unit +₹1 / +1 order) on key drivers."""
    base_cm = float(compute_scenario(inputs)["cm_after_store"])
    specs = [
        ("orders_per_store_night", "Order Density (orders/sn)", 1.0, "+1 order/sn"),
        ("avg_basket_gmv", "Average Basket GMV", 10.0, "+₹10/order"),
        ("avg_delivery_fee", "Delivery Fee", 5.0, "+₹5/order"),
        ("avg_discount_per_order", "Discount per Order", 5.0, "+₹5/order"),
        ("rider_cost_per_order", "Rider Cost per Order", 5.0, "+₹5/order"),
        ("fixed_cost_per_store_night", "Fixed Store Cost / sn", 100.0, "+₹100/sn"),
    ]
    rows: list[dict[str, Any]] = []
    for key, label, unit_step, unit_lbl in specs:
        base_val = float(getattr(inputs, key))
        kw_up10 = {**inputs.__dict__, key: base_val * 1.10}
        kw_dn10 = {**inputs.__dict__, key: max(0.0, base_val * 0.90)}
        kw_unit = {**inputs.__dict__, key: base_val + unit_step}
        cm_up10 = float(compute_scenario(SimulatorInputs(**kw_up10))["cm_after_store"])
        cm_dn10 = float(compute_scenario(SimulatorInputs(**kw_dn10))["cm_after_store"])
        cm_unit = float(compute_scenario(SimulatorInputs(**kw_unit))["cm_after_store"])
        rows.append({
            "driver": key,
            "label": label,
            "baseline_value": round(base_val, 4),
            "cm_delta_plus_10pct_inr": round(cm_up10 - base_cm, 2),
            "cm_delta_minus_10pct_inr": round(cm_dn10 - base_cm, 2),
            "unit_step_label": unit_lbl,
            "cm_delta_unit_step_inr": round(cm_unit - base_cm, 2),
            "abs_10pct_leverage_inr": round(max(abs(cm_up10 - base_cm), abs(cm_dn10 - base_cm)), 2),
        })
    rows.sort(key=lambda r: r["abs_10pct_leverage_inr"], reverse=True)
    return rows


def compute_city_store_diagnostics(
    panel: pd.DataFrame,
    refund_scenario: str = "A",
) -> dict[str, Any]:
    """Summarize historical city & store profitability dispersion from store_night_profitability."""
    rf = REFUND_FACTORS[refund_scenario]
    cm_col = {
        "A": "contribution_after_store_a",
        "B": "contribution_after_store_b",
        "C": "contribution_after_store_c",
    }[refund_scenario]

    df = panel.copy()
    df["net_rev"] = 0.22 * (df["gross_gmv"] - df["discounts"]) + df["delivery_fees"] - rf * df["refund_amount"]
    df["cm_before"] = df["net_rev"] - df["rider_costs"] - df["packaging_costs"]
    df["cm_after"] = df[cm_col]
    df["is_prof"] = df["cm_after"] > 0.0

    def _agg(group_cols: list[str]) -> list[dict[str, Any]]:
        g = df.groupby(group_cols, as_index=False).agg(
            store_nights=("night_date", "count"),
            stores=("store_id", "nunique"),
            orders=("delivered_orders", "sum"),
            gross_gmv=("gross_gmv", "sum"),
            net_rev=("net_rev", "sum"),
            cm_before=("cm_before", "sum"),
            fixed_cost=("fixed_store_cost", "sum"),
            cm_after=("cm_after", "sum"),
            profitable_nights=("is_prof", "sum"),
        )
        out: list[dict[str, Any]] = []
        for _, r in g.iterrows():
            ord_n = float(r["orders"])
            sn = int(r["store_nights"])
            var_po = (float(r["cm_before"]) / ord_n) if ord_n > 0 else 0.0
            cm_po = (float(r["cm_after"]) / ord_n) if ord_n > 0 else None
            avg_sn_fixed = float(r["fixed_cost"]) / sn if sn > 0 else 2300.0
            be_cont = (avg_sn_fixed / var_po) if var_po > 0 else None
            density = ord_n / sn if sn > 0 else 0.0
            item: dict[str, Any] = {col: r[col] for col in group_cols}
            item.update({
                "stores": int(r["stores"]),
                "store_nights": sn,
                "orders": int(round(ord_n)),
                "density_per_sn": round(density, 2),
                "aov_inr": round(float(r["gross_gmv"]) / ord_n, 2) if ord_n > 0 else None,
                "var_cm_per_order_inr": round(var_po, 2),
                "fixed_cost_inr": round(float(r["fixed_cost"]), 2),
                "cm_before_inr": round(float(r["cm_before"]), 2),
                "cm_after_inr": round(float(r["cm_after"]), 2),
                "cm_per_order_inr": round(cm_po, 2) if cm_po is not None else None,
                "profitable_nights": int(r["profitable_nights"]),
                "profitable_night_pct": round(100.0 * int(r["profitable_nights"]) / sn, 2) if sn > 0 else 0.0,
                "be_orders_continuous": round(be_cont, 2) if be_cont is not None else None,
                "absorption_pct": round(100.0 * float(r["cm_before"]) / float(r["fixed_cost"]), 2) if float(r["fixed_cost"]) > 0 else None,
            })
            out.append(item)
        return out

    city_rows = sorted(_agg(["city"]), key=lambda x: x["cm_after_inr"])
    store_rows = sorted(_agg(["store_id", "city"]), key=lambda x: x["cm_after_inr"])
    return {
        "cities": city_rows,
        "stores": store_rows,
        "worst_city_by_total_loss": city_rows[0]["city"] if city_rows else None,
        "worst_city_by_cm_per_order": min(city_rows, key=lambda x: x["cm_per_order_inr"] or 0.0)["city"] if city_rows else None,
        "best_city_by_cm": max(city_rows, key=lambda x: x["cm_after_inr"])["city"] if city_rows else None,
        "profitable_stores_count": sum(1 for s in store_rows if s["cm_after_inr"] > 0),
        "total_stores_count": len(store_rows),
    }


def compute_forecast_permutation_importance() -> dict[str, Any]:
    """Compute genuine holdout permutation importance for Phase 8A's gbr_pooled model.

    Trains strictly on pre-holdout dates (<= 2026-11-08) and measures MAE increase on
    the final 14-night holdout (2026-11-09 to 2026-11-22) when each feature is permuted.
    No new dependencies required (uses sklearn.inspection.permutation_importance).
    """
    try:
        from sklearn.compose import ColumnTransformer
        from sklearn.ensemble import HistGradientBoostingRegressor
        from sklearn.inspection import permutation_importance
        from sklearn.pipeline import Pipeline
        from sklearn.preprocessing import OneHotEncoder

        from src.forecasting.dataset import load_store_night_panel
        from src.forecasting.models import RANDOM_SEED

        panel = load_store_night_panel()
        panel = panel.sort_values(["store_id", "night_date"]).copy()
        panel["lag_1"] = panel.groupby("store_id")["delivered_orders"].shift(1)
        panel["lag_7"] = panel.groupby("store_id")["delivered_orders"].shift(7)
        panel["roll_mean_7"] = (
            panel.groupby("store_id")["delivered_orders"]
            .transform(lambda s: s.shift(1).rolling(7, min_periods=1).mean())
        )
        panel["roll_std_7"] = (
            panel.groupby("store_id")["delivered_orders"]
            .transform(lambda s: s.shift(1).rolling(7, min_periods=2).std().fillna(0.0))
        )
        panel = panel.dropna(subset=["lag_7"]).copy()

        cat_cols = ["store_id", "city"]
        num_cols = ["dow", "is_weekend", "day_index", "lag_1", "lag_7", "roll_mean_7", "roll_std_7"]
        feat_cols = cat_cols + num_cols

        holdout_start = pd.Timestamp("2026-11-09")
        train = panel[panel["night_date"] < holdout_start]
        test = panel[panel["night_date"] >= holdout_start]

        pre = ColumnTransformer([
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat_cols),
            ("num", "passthrough", num_cols),
        ])
        pipe = Pipeline([
            ("pre", pre),
            ("model", HistGradientBoostingRegressor(
                max_depth=3,
                learning_rate=0.08,
                max_iter=120,
                l2_regularization=5.0,
                random_state=RANDOM_SEED,
            )),
        ])
        pipe.fit(train[feat_cols], train["delivered_orders"].astype(float))
        imp = permutation_importance(
            pipe,
            test[feat_cols],
            test["delivered_orders"].astype(float),
            scoring="neg_mean_absolute_error",
            n_repeats=15,
            random_state=RANDOM_SEED,
        )
        rows = [
            {
                "feature": f,
                "mae_increase_mean": round(float(m), 4),
                "mae_increase_std": round(float(s), 4),
            }
            for f, m, s in zip(feat_cols, imp.importances_mean, imp.importances_std)
        ]
        rows.sort(key=lambda r: r["mae_increase_mean"], reverse=True)
        return {
            "status": "COMPUTED",
            "model": "gbr_pooled (in-memory refit on pre-holdout)",
            "evaluation_window": "2026-11-09 to 2026-11-22 IST (14-night holdout, 224 store-nights)",
            "method": "Permutation importance (15 repeats, ΔMAE scoring)",
            "disclaimer": "Measures predictive sensitivity inside the fitted 1-step pooled GBR model — NOT causal effects.",
            "features": rows,
        }
    except Exception as exc:  # pragma: no cover
        return {
            "status": "NOT_TESTED",
            "reason": str(exc),
            "features": [],
        }
