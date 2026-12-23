"""Management monitoring scorecard anchored to the actual static data cutoff (2026-11-22 IST)."""

from __future__ import annotations

from typing import Any

from src.decision_intelligence.schemas import MonitoringMetric


def build_monitoring_scorecard(
    baseline_fin: dict[str, Any],
    actual_density: float,
    refund_rate_pct: float,
    forecast_meta: dict[str, Any] | None = None,
) -> list[MonitoringMetric]:
    """Create proposed management monitoring scorecard (NO fabricated live-feed values)."""
    cutoff = "2026-11-22 IST (static snapshot)"
    cm_post = float(baseline_fin.get("cm_after_store", 0.0))
    cm_po = float(baseline_fin.get("cm_after_per_order") or 0.0)
    var_po = float(baseline_fin.get("cm_before_per_order") or 0.0)
    rider_po = float(baseline_fin.get("rider_costs", 0.0)) / max(1.0, float(baseline_fin.get("total_orders", 1.0)))
    fc_wape = forecast_meta.get("holdout_7d", {}).get("wape_pct", 14.53) if forecast_meta else 14.53
    fc_cov = forecast_meta.get("holdout_coverage_80_pct", 83.93) if forecast_meta else 83.93

    return [
        MonitoringMetric(
            metric_id="MON-01",
            metric_name="Night Post-Fixed Contribution (Weekly, Period-Matched)",
            scope="All 16 Night-Enabled Stores",
            current_baseline=f"₹{cm_post:,.2f} (56 nights)",
            data_cutoff=cutoff,
            green_threshold=">= ₹0 / week",
            amber_threshold="−₹40,000 to −₹1 / week",
            red_threshold="< −₹40,000 / week",
            cadence="Weekly (Mon IST)",
            owner_role="CFO / Financial Planning",
            data_source="store_night_profitability (period-matched fixed costs)",
            decision_trigger="2 consecutive Red weeks triggers immediate review of pause/restructure options.",
        ),
        MonitoringMetric(
            metric_id="MON-02",
            metric_name="Night Contribution per Delivered Order",
            scope="Network & Per City",
            current_baseline=f"₹{cm_po:,.2f} / order",
            data_cutoff=cutoff,
            green_threshold=">= ₹0 / order",
            amber_threshold="−₹15 to −₹0.01 / order",
            red_threshold="< −₹15 / order",
            cadence="Weekly",
            owner_role="CFO / City Ops Leads",
            data_source="order_unit_economics + store_night_profitability",
            decision_trigger="Expansion blocked while aggregate CM/order < ₹0 under verified refund policy.",
        ),
        MonitoringMetric(
            metric_id="MON-03",
            metric_name="Order Density (Orders per Eligible Store-Night)",
            scope="Per Store / City",
            current_baseline=f"{actual_density:.2f} orders/sn",
            data_cutoff=cutoff,
            green_threshold=">= 48 orders/sn (integer BE target)",
            amber_threshold="38–47 orders/sn",
            red_threshold="< 38 orders/sn",
            cadence="Daily / Weekly Rollup",
            owner_role="Head of Growth & City Ops",
            data_source="night_store_calendar + orders_reconciled",
            decision_trigger="Sustained < 30 orders/sn places hub in human cost/hours review queue.",
        ),
        MonitoringMetric(
            metric_id="MON-04",
            metric_name="Variable Contribution per Night Order",
            scope="Network",
            current_baseline=f"₹{var_po:,.2f} / order",
            data_cutoff=cutoff,
            green_threshold=">= ₹55 / order",
            amber_threshold="₹45–₹54.99 / order",
            red_threshold="< ₹45 / order",
            cadence="Weekly",
            owner_role="Pricing & Category Lead",
            data_source="order_unit_economics",
            decision_trigger="Red band signals basket/fee erosion or rider cost blowout.",
        ),
        MonitoringMetric(
            metric_id="MON-05",
            metric_name="Night Rider Cost per Order",
            scope="Network / Hour Band",
            current_baseline=f"₹{rider_po:,.2f} / order",
            data_cutoff=cutoff,
            green_threshold="<= ₹52 / order",
            amber_threshold="₹52.01–₹60.00 / order",
            red_threshold="> ₹60.00 / order",
            cadence="Weekly",
            owner_role="COO / Fleet Operations",
            data_source="cost_rider_by_hour_clean + order_unit_economics",
            decision_trigger="> ₹63/order sustained escalates dispatch/batching intervention.",
        ),
        MonitoringMetric(
            metric_id="MON-06",
            metric_name="Attributed Refund Rate (% of Gross GMV)",
            scope="Night Delivered Cohort",
            current_baseline=f"{refund_rate_pct:.2f}%",
            data_cutoff=cutoff,
            green_threshold="<= 2.5%",
            amber_threshold="2.51%–3.50%",
            red_threshold="> 3.50%",
            cadence="Weekly",
            owner_role="Financial Controller & Ops",
            data_source="refund_transactions + orders_reconciled",
            decision_trigger="Spike > 3.5% triggers root-cause quality & fulfillment audit.",
        ),
        MonitoringMetric(
            metric_id="MON-07",
            metric_name="Rolling 7-Day Forecast WAPE (gbr_pooled)",
            scope="16 Stores Holdout Monitor",
            current_baseline=f"{fc_wape:.2f}% (80% cov: {fc_cov:.1f}%)",
            data_cutoff=cutoff,
            green_threshold="<= 18% WAPE (75–88% cov)",
            amber_threshold="18.01%–22.00% WAPE",
            red_threshold="> 22.00% WAPE or < 65% cov",
            cadence="Weekly Retrain Audit",
            owner_role="ML / Forecasting Lead",
            data_source="forecast_backtest_results",
            decision_trigger="Red band requires fallback to baseline model & manual event override.",
        ),
        MonitoringMetric(
            metric_id="MON-08",
            metric_name="Pilot ITT Night Variable CM / Assigned User",
            scope="Future 3-Arm Pilot Cohort",
            current_baseline="Baseline pending pilot launch",
            data_cutoff="Pre-launch (not live)",
            green_threshold="Positive vs. control (Bonferroni p < 0.025)",
            amber_threshold="CI overlaps 0 / inconclusive",
            red_threshold="Negative vs. control",
            cadence="Midpoint & End-of-Pilot",
            owner_role="Analytics Lead & Head of Growth",
            data_source="Pre-registered pilot ITT table (NOT yet live)",
            decision_trigger="Negative CI upper bound halts candidate pricing arm.",
        ),
    ]
