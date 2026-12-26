"""Connect demand forecasts to the validated Python simulator engine (Scenarios A/B/C)."""

from __future__ import annotations

import pandas as pd

from src.dashboard.simulator import SimulatorInputs, compute_scenario


def classify_be_risk(lo80_density: float, hi80_density: float, be_cont: float | None) -> str:
    """Evidence-based classification comparing 80% forecast density range vs. break-even threshold."""
    if be_cont is None:
        return "INSUFFICIENT_EVIDENCE"
    if lo80_density >= be_cont:
        return "ABOVE_BREAK_EVEN"
    if hi80_density < be_cont:
        return "BELOW_BREAK_EVEN"
    return "OVERLAPS_BREAK_EVEN"


def build_financial_outlook(
    store_fc_df: pd.DataFrame,
    store_ue_df: pd.DataFrame,
    cost_gm_rate: float = 0.22,
    horizons: tuple[int, ...] = (7, 14),
) -> pd.DataFrame:
    """Compute conditional financial outcomes for each store & city × horizon × refund scenario."""
    rows: list[dict] = []
    ue_map = store_ue_df.set_index("store_id")

    for horizon in horizons:
        sub_h = store_fc_df[store_fc_df["horizon_days"] == horizon]
        for store_id, sdf in sub_h.groupby("store_id", sort=True):
            u = ue_map.loc[store_id]
            fc_mean_density = float(sdf["y_pred"].mean())
            fc_lo80_density = float(sdf["lo_80"].mean())
            fc_hi80_density = float(sdf["hi_80"].mean())

            for scen in ("A", "B", "C"):
                inp = SimulatorInputs(
                    orders_per_store_night=fc_mean_density,
                    avg_basket_gmv=float(u["avg_basket_gmv"]),
                    avg_delivery_fee=float(u["avg_delivery_fee"]),
                    avg_discount_per_order=float(u["avg_discount_per_order"]),
                    rider_cost_per_order=float(u["avg_rider_cost"]),
                    packaging_cost_per_order=float(u["avg_packaging_cost"]),
                    fixed_cost_per_store_night=float(u["fixed_cost_per_store_night"]),
                    operating_store_nights=horizon,
                    refund_rate_pct=float(u["refund_rate_pct"]),
                    refund_scenario=scen,
                    gross_margin_rate=cost_gm_rate,
                )
                r = compute_scenario(inp)
                be_cont = r["break_even_orders_continuous"]
                risk = classify_be_risk(fc_lo80_density, fc_hi80_density, be_cont)
                rows.append({
                    "level": "store",
                    "entity_id": store_id,
                    "city": str(u["city"]),
                    "horizon_days": horizon,
                    "refund_scenario": scen,
                    "operating_store_nights": horizon,
                    "hist_density_per_sn": round(float(u["hist_density"]), 2),
                    "forecast_density_per_sn": round(fc_mean_density, 2),
                    "forecast_lo80_density": round(fc_lo80_density, 2),
                    "forecast_hi80_density": round(fc_hi80_density, 2),
                    "forecast_orders_total": round(float(r["total_orders"]), 1),
                    "gross_gmv_inr": round(float(r["gross_gmv"]), 2),
                    "net_revenue_inr": round(float(r["net_revenue"]), 2),
                    "variable_costs_inr": round(float(r["variable_costs"]), 2),
                    "fixed_costs_inr": round(float(r["fixed_costs"]), 2),
                    "cm_before_fixed_inr": round(float(r["cm_before_store"]), 2),
                    "cm_after_fixed_inr": round(float(r["cm_after_store"]), 2),
                    "cm_per_order_inr": round(float(r["cm_after_per_order"]), 2) if r["cm_after_per_order"] is not None else None,
                    "be_orders_continuous": round(float(be_cont), 2) if be_cont is not None else None,
                    "be_orders_rounded": r["break_even_orders_rounded"],
                    "density_gap_to_be": round(fc_mean_density - float(be_cont), 2) if be_cont is not None else None,
                    "risk_classification": risk,
                })

        # Roll up city & overall totals cleanly using summed store outcomes + weighted density
        h_store = pd.DataFrame([r for r in rows if r["level"] == "store" and r["horizon_days"] == horizon])
        for scen in ("A", "B", "C"):
            ss = h_store[h_store["refund_scenario"] == scen]
            for city, cg in ss.groupby("city", sort=True):
                sn = int(cg["operating_store_nights"].sum())
                tot_ord = float(cg["forecast_orders_total"].sum())
                cm_pre = float(cg["cm_before_fixed_inr"].sum())
                fixed = float(cg["fixed_costs_inr"].sum())
                cm_after = float(cg["cm_after_fixed_inr"].sum())
                fc_d = tot_ord / sn if sn > 0 else 0.0
                lo_d = float((cg["forecast_lo80_density"] * cg["operating_store_nights"]).sum() / sn)
                hi_d = float((cg["forecast_hi80_density"] * cg["operating_store_nights"]).sum() / sn)
                be_c = (fixed / sn) / (cm_pre / tot_ord) if (tot_ord > 0 and cm_pre > 0) else None
                rows.append({
                    "level": "city",
                    "entity_id": city,
                    "city": city,
                    "horizon_days": horizon,
                    "refund_scenario": scen,
                    "operating_store_nights": sn,
                    "hist_density_per_sn": round(float(cg["hist_density_per_sn"].mean()), 2),
                    "forecast_density_per_sn": round(fc_d, 2),
                    "forecast_lo80_density": round(lo_d, 2),
                    "forecast_hi80_density": round(hi_d, 2),
                    "forecast_orders_total": round(tot_ord, 1),
                    "gross_gmv_inr": round(float(cg["gross_gmv_inr"].sum()), 2),
                    "net_revenue_inr": round(float(cg["net_revenue_inr"].sum()), 2),
                    "variable_costs_inr": round(float(cg["variable_costs_inr"].sum()), 2),
                    "fixed_costs_inr": round(fixed, 2),
                    "cm_before_fixed_inr": round(cm_pre, 2),
                    "cm_after_fixed_inr": round(cm_after, 2),
                    "cm_per_order_inr": round(cm_after / tot_ord, 2) if tot_ord > 0 else None,
                    "be_orders_continuous": round(float(be_c), 2) if be_c is not None else None,
                    "be_orders_rounded": int(-(-be_c // 1)) if be_c is not None else None,
                    "density_gap_to_be": round(fc_d - float(be_c), 2) if be_c is not None else None,
                    "risk_classification": classify_be_risk(lo_d, hi_d, be_c),
                })

            sn_all = int(ss["operating_store_nights"].sum())
            tot_ord_all = float(ss["forecast_orders_total"].sum())
            cm_pre_all = float(ss["cm_before_fixed_inr"].sum())
            fixed_all = float(ss["fixed_costs_inr"].sum())
            cm_after_all = float(ss["cm_after_fixed_inr"].sum())
            fc_d_all = tot_ord_all / sn_all if sn_all > 0 else 0.0
            lo_d_all = float((ss["forecast_lo80_density"] * ss["operating_store_nights"]).sum() / sn_all)
            hi_d_all = float((ss["forecast_hi80_density"] * ss["operating_store_nights"]).sum() / sn_all)
            be_c_all = (fixed_all / sn_all) / (cm_pre_all / tot_ord_all) if (tot_ord_all > 0 and cm_pre_all > 0) else None
            rows.append({
                "level": "overall",
                "entity_id": "ALL_NIGHT_STORES",
                "city": "All 4 Markets",
                "horizon_days": horizon,
                "refund_scenario": scen,
                "operating_store_nights": sn_all,
                "hist_density_per_sn": round(float(ss["hist_density_per_sn"].mean()), 2),
                "forecast_density_per_sn": round(fc_d_all, 2),
                "forecast_lo80_density": round(lo_d_all, 2),
                "forecast_hi80_density": round(hi_d_all, 2),
                "forecast_orders_total": round(tot_ord_all, 1),
                "gross_gmv_inr": round(float(ss["gross_gmv_inr"].sum()), 2),
                "net_revenue_inr": round(float(ss["net_revenue_inr"].sum()), 2),
                "variable_costs_inr": round(float(ss["variable_costs_inr"].sum()), 2),
                "fixed_costs_inr": round(fixed_all, 2),
                "cm_before_fixed_inr": round(cm_pre_all, 2),
                "cm_after_fixed_inr": round(cm_after_all, 2),
                "cm_per_order_inr": round(cm_after_all / tot_ord_all, 2) if tot_ord_all > 0 else None,
                "be_orders_continuous": round(float(be_c_all), 2) if be_c_all is not None else None,
                "be_orders_rounded": int(-(-be_c_all // 1)) if be_c_all is not None else None,
                "density_gap_to_be": round(fc_d_all - float(be_c_all), 2) if be_c_all is not None else None,
                "risk_classification": classify_be_risk(lo_d_all, hi_d_all, be_c_all),
            })

    return pd.DataFrame(rows)
