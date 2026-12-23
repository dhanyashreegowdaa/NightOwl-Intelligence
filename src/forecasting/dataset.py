"""Leakage-free store-night forecasting dataset & feature engineering."""

from __future__ import annotations

from pathlib import Path

import duckdb
import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent.parent
DUCKDB_PATH = ROOT_DIR / "data" / "processed" / "nightowl.duckdb"


def load_store_night_panel(duckdb_path: Path = DUCKDB_PATH) -> pd.DataFrame:
    """Load validated eligible post-launch store-night panel from DuckDB (read-only).

    Guarantees one row per eligible night-enabled store per operating night,
    preserving zero-order nights.
    """
    con = duckdb.connect(str(duckdb_path), read_only=True)
    try:
        df = con.execute("""
            SELECT
              store_id,
              city,
              CAST(night_date AS DATE) AS night_date,
              week_number,
              delivered_orders,
              gross_gmv,
              discounts,
              delivery_fees,
              refund_amount,
              rider_costs,
              packaging_costs,
              fixed_store_cost
            FROM store_night_profitability
            ORDER BY store_id, night_date
        """).df()
    finally:
        con.close()

    df["night_date"] = pd.to_datetime(df["night_date"])
    df["delivered_orders"] = df["delivered_orders"].astype(float)
    df = df.sort_values(["store_id", "night_date"]).reset_index(drop=True)

    # Completeness assertion
    n_stores = df["store_id"].nunique()
    n_dates = df["night_date"].nunique()
    if len(df) != n_stores * n_dates:
        raise ValueError(f"Panel incomplete: {len(df)} rows != {n_stores} stores × {n_dates} dates")
    if df.duplicated(subset=["store_id", "night_date"]).any():
        raise ValueError("Duplicate (store_id, night_date) keys detected")

    launch_date = df["night_date"].min()
    df["day_index"] = (df["night_date"] - launch_date).dt.days.astype(int)
    df["dow"] = df["night_date"].dt.day_of_week.astype(int)  # 0=Mon..6=Sun
    df["is_weekend"] = (df["dow"] >= 5).astype(int)
    return df


def add_past_only_features(panel: pd.DataFrame) -> pd.DataFrame:
    """Add strictly causal (past-only) lag and rolling demand features per store.

    Every rolling statistic uses shift(1) so target y_t is NEVER included in its
    own feature vector.
    """
    out = panel.sort_values(["store_id", "night_date"]).copy()
    g = out.groupby("store_id", sort=False)["delivered_orders"]

    out["lag_1"] = g.shift(1)
    out["lag_7"] = g.shift(7)
    out["roll_mean_7"] = g.transform(lambda s: s.shift(1).rolling(7, min_periods=1).mean())
    out["roll_std_7"] = g.transform(lambda s: s.shift(1).rolling(7, min_periods=2).std(ddof=1).fillna(0.0))
    out["roll_mean_14"] = g.transform(lambda s: s.shift(1).rolling(14, min_periods=1).mean())
    return out


def compute_store_unit_economics_assumptions(panel: pd.DataFrame) -> pd.DataFrame:
    """Compute observed post-launch average unit economics per store for conditional financial forecasts."""
    agg = (
        panel.groupby(["store_id", "city"], as_index=False)
        .agg(
            hist_store_nights=("night_date", "count"),
            hist_orders=("delivered_orders", "sum"),
            hist_gross_gmv=("gross_gmv", "sum"),
            hist_discounts=("discounts", "sum"),
            hist_delivery_fees=("delivery_fees", "sum"),
            hist_refunds=("refund_amount", "sum"),
            hist_rider_costs=("rider_costs", "sum"),
            hist_packaging_costs=("packaging_costs", "sum"),
            hist_fixed_cost=("fixed_store_cost", "sum"),
        )
    )
    denom = agg["hist_orders"].replace(0.0, np.nan)
    agg["hist_density"] = agg["hist_orders"] / agg["hist_store_nights"]
    agg["avg_basket_gmv"] = (agg["hist_gross_gmv"] / denom).fillna(0.0)
    agg["avg_discount_per_order"] = (agg["hist_discounts"] / denom).fillna(0.0)
    agg["avg_delivery_fee"] = (agg["hist_delivery_fees"] / denom).fillna(0.0)
    agg["avg_rider_cost"] = (agg["hist_rider_costs"] / denom).fillna(58.0)
    agg["avg_packaging_cost"] = (agg["hist_packaging_costs"] / denom).fillna(7.0)
    agg["fixed_cost_per_store_night"] = agg["hist_fixed_cost"] / agg["hist_store_nights"]
    agg["refund_rate_pct"] = (100.0 * agg["hist_refunds"] / agg["hist_gross_gmv"].replace(0.0, np.nan)).fillna(0.0)
    return agg
