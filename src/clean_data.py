"""Reproducible Phase 2 data cleaning, transformation, and reconciliation pipeline.

Reads raw files strictly read-only from data/raw/, writes clean analytical Parquet
tables and a DuckDB warehouse (data/processed/nightowl.duckdb), plus structured
cleaning audit artifacts in reports/.

Does NOT modify data/raw/ and does NOT compute final competition answers (Q1-Q12)
or final A/B test hypothesis tests.

Usage (from repository root, inside .venv):
    python src/clean_data.py
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
REPORTS_DIR = ROOT_DIR / "reports"
DUCKDB_PATH = PROCESSED_DIR / "nightowl.duckdb"

ALL_RAW_FILES = [
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv",
    "cost_sheet.json",
    "questions.md",
    "README.md",
]

# Verified canonical city mappings from Phase 1 profiling (13 raw values -> 4 canonical)
CITY_MAPPING: dict[str, str] = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad",
}
CANONICAL_CITIES = {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}

# Official competition boundaries (IST = UTC+05:30)
IST_TZ = "Asia/Kolkata"
OBSERVATION_START_IST = pd.Timestamp("2026-08-03 00:00:00", tz=IST_TZ)
LAUNCH_IST = pd.Timestamp("2026-09-28 00:00:00", tz=IST_TZ)
OBSERVATION_END_EXCLUSIVE_IST = pd.Timestamp("2026-11-23 00:00:00", tz=IST_TZ)
NIGHT_HOURS = frozenset({0, 1, 2, 3})  # 00:00 inclusive to 04:00 exclusive IST

EXPECTED_PRE_LAUNCH_DAYS = 56
EXPECTED_POST_LAUNCH_NIGHTS = 56


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def standardize_city(series: pd.Series, strict: bool = True) -> pd.Series:
    """Trim whitespace, normalize case/aliases, and map to canonical city names.

    Raises ValueError in strict mode if any value fails to map to a canonical city.
    """
    cleaned = series.astype(str).str.strip().str.lower()
    mapped = cleaned.map(CITY_MAPPING)
    unmapped_mask = mapped.isna()
    if strict and unmapped_mask.any():
        bad_vals = sorted(series[unmapped_mask].unique().tolist())
        raise ValueError(f"Unmapped city value(s) encountered: {bad_vals}")
    return mapped.fillna(series.astype(str).str.strip())


def convert_timestamps_to_ist(
    created_at_raw: pd.Series,
    source_system: pd.Series | None = None,
    strict_source_check: bool = True,
) -> tuple[pd.Series, pd.Series]:
    """Convert raw mixed UTC ('Z' / '+00:00') and naive IST strings to tz-aware IST once.

    Guardrails:
    - Never applies the +05:30 offset twice: explicit UTC strings are parsed with
      utc=True and converted via tz_convert('Asia/Kolkata'); naive strings are
      localized (not shifted) to 'Asia/Kolkata'; '+05:30' strings are preserved as IST.
    - When source_system is provided and strict_source_check=True, verifies the
      expected coupling ('legacy_pos' -> UTC, 'app' -> naive IST).

    Returns (created_at_ist, is_utc_raw).
    """
    raw_str = created_at_raw.astype(str)
    is_utc_z = raw_str.str.endswith("Z")
    is_utc_offset = raw_str.str.endswith("+00:00")
    is_ist_offset = raw_str.str.endswith("+05:30")
    is_utc_raw = is_utc_z | is_utc_offset
    is_naive = (~is_utc_raw) & (~is_ist_offset) & (raw_str != "")

    if strict_source_check and source_system is not None:
        src = source_system.astype(str)
        bad_legacy = (src == "legacy_pos") & (~is_utc_raw)
        bad_app = (src == "app") & (~is_naive)
        unknown_src = ~src.isin(["app", "legacy_pos"])
        if bad_legacy.any() or bad_app.any() or unknown_src.any():
            raise ValueError(
                "Unexpected source_system/timestamp coupling: "
                f"bad_legacy={int(bad_legacy.sum())}, bad_app={int(bad_app.sum())}, "
                f"unknown_src={int(unknown_src.sum())}"
            )

    result = pd.Series(pd.NaT, index=created_at_raw.index, dtype=f"datetime64[us, {IST_TZ}]")

    if is_utc_raw.any():
        parsed_utc = pd.to_datetime(raw_str[is_utc_raw], utc=True, errors="raise")
        result.loc[is_utc_raw] = parsed_utc.dt.tz_convert(IST_TZ).astype(f"datetime64[us, {IST_TZ}]")

    if is_ist_offset.any():
        parsed_ist_off = pd.to_datetime(raw_str[is_ist_offset], utc=True, errors="raise")
        result.loc[is_ist_offset] = parsed_ist_off.dt.tz_convert(IST_TZ).astype(
            f"datetime64[us, {IST_TZ}]"
        )

    if is_naive.any():
        parsed_naive = pd.to_datetime(raw_str[is_naive], errors="raise")
        # Localize naive wall-clock time as IST without shifting hours
        result.loc[is_naive] = parsed_naive.dt.tz_localize(IST_TZ).astype(
            f"datetime64[us, {IST_TZ}]"
        )

    if result.isna().any():
        raise ValueError(f"Unparseable timestamps found: {int(result.isna().sum())}")

    return result, is_utc_raw.astype(bool)


def ensure_ist_once(series: pd.Series) -> pd.Series:
    """Idempotent helper: if already tz-aware, convert safely without re-localizing."""
    if getattr(series.dt, "tz", None) is None:
        return series.dt.tz_localize(IST_TZ).astype(f"datetime64[us, {IST_TZ}]")
    return series.dt.tz_convert(IST_TZ).astype(f"datetime64[us, {IST_TZ}]")


def derive_time_features(created_at_ist: pd.Series) -> pd.DataFrame:
    """Derive official IST calendar, night/day, and launch-period columns."""
    ts = ensure_ist_once(created_at_ist)
    order_hour = ts.dt.hour.astype("int32")
    is_night = order_hour.isin(NIGHT_HOURS)
    is_post_launch = ts >= LAUNCH_IST
    day_diff = (ts.dt.normalize() - OBSERVATION_START_IST.normalize()).dt.days
    week_number = (day_diff // 7 + 1).astype("int32")

    return pd.DataFrame(
        {
            "order_date": ts.dt.date,
            "order_hour": order_hour,
            "day_of_week": ts.dt.day_name(),
            "day_of_week_num": ts.dt.day_of_week.astype("int32"),  # 0=Monday .. 6=Sunday
            "week_number": week_number,
            "is_night": is_night.astype(bool),
            "day_night_band": np.where(is_night, "night", "day"),
            "is_post_launch": is_post_launch.astype(bool),
            "launch_period": np.where(is_post_launch, "post_launch", "pre_launch"),
        },
        index=created_at_ist.index,
    )


def deduplicate_orders(
    raw_orders: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Apply two-step auditable deduplication preserving legitimate -R refund rows.

    Step A: Remove exact raw duplicates across all 15 columns (keep='first').
    Step B: Standardize city and convert created_at to IST, then check all remaining
            repeated order_ids. Raise ValueError if any true data conflicts exist
            outside city spelling and source_system/UTC formatting. Otherwise remove
            semantic duplicates using deterministic tie-breaker:
            prefer source_system='app', then canonical city spelling, then raw order.

    Returns (unique_orders, exact_dup_audit, semantic_dup_audit, stats_dict).
    """
    raw_row_count = len(raw_orders)
    orders_with_pos = raw_orders.copy()
    orders_with_pos["_raw_row_num"] = np.arange(1, raw_row_count + 1, dtype=np.int64)

    # Step A: Exact duplicate removal across all 15 original columns
    exact_dup_mask = raw_orders.duplicated(keep="first")
    exact_dup_audit = orders_with_pos.loc[exact_dup_mask].copy()
    exact_dup_audit["exclusion_stage"] = "step_1_exact_dedup"
    exact_dup_audit["exclusion_reason"] = "exact_duplicate_all_15_columns"

    after_exact = orders_with_pos.loc[~exact_dup_mask].copy()

    # Standardize city and convert timestamps to IST on remaining rows (preserving originals)
    after_exact["city_raw"] = after_exact["city"]
    after_exact["created_at_raw"] = after_exact["created_at"]
    after_exact["city"] = standardize_city(after_exact["city_raw"], strict=True)
    created_ist, is_utc_raw = convert_timestamps_to_ist(
        after_exact["created_at_raw"],
        source_system=after_exact["source_system"],
        strict_source_check=True,
    )
    after_exact["created_at_ist"] = created_ist
    after_exact["is_utc_raw"] = is_utc_raw

    # Step B: Check repeated order_ids for genuine conflicts vs representation duplicates
    semantic_cols = [
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "created_at_ist",
        "status",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
        "is_test",
    ]
    rep_mask = after_exact.duplicated(subset=["order_id"], keep=False)
    conflicting_ids = 0
    if rep_mask.any():
        nunique_check = after_exact.loc[rep_mask].groupby("order_id", sort=False)[semantic_cols].nunique(
            dropna=False
        )
        conflicting_ids = int((nunique_check.max(axis=1) > 1).sum())
        if conflicting_ids > 0:
            raise ValueError(
                f"Detected {conflicting_ids} order_id(s) with conflicting non-formatting values "
                "after city and IST normalization. Halting instead of silently dropping."
            )

    # Deterministic tie-breaker: prefer 'app' (0) over 'legacy_pos' (1),
    # canonical raw city (0) over non-canonical (1), then earliest raw row number.
    after_exact["_src_rank"] = np.where(after_exact["source_system"] == "app", 0, 1)
    after_exact["_city_canon_rank"] = np.where(after_exact["city_raw"].isin(CANONICAL_CITIES), 0, 1)
    after_exact = after_exact.sort_values(
        by=["order_id", "_src_rank", "_city_canon_rank", "_raw_row_num"],
        kind="mergesort",
    )

    sem_dup_mask = after_exact.duplicated(subset=["order_id"], keep="first")
    semantic_dup_audit = after_exact.loc[sem_dup_mask].copy()
    semantic_dup_audit["exclusion_stage"] = "step_2_semantic_dedup"
    semantic_dup_audit["exclusion_reason"] = "semantic_duplicate_city_or_tz_variant"

    # Check source_system pair composition of semantic duplicate groups
    rep_after_exact = after_exact.loc[rep_mask].copy()
    pair_breakdown: dict[str, int] = {}
    if not rep_after_exact.empty:
        pair_series = rep_after_exact.groupby("order_id")["source_system"].apply(
            lambda x: "+".join(sorted(x.tolist()))
        )
        pair_breakdown = {str(k): int(v) for k, v in pair_series.value_counts().items()}

    unique_orders = after_exact.loc[~sem_dup_mask].drop(
        columns=["_src_rank", "_city_canon_rank"]
    ).sort_values("_raw_row_num").reset_index(drop=True)

    stats = {
        "raw_rows": raw_row_count,
        "exact_duplicates_removed": int(exact_dup_mask.sum()),
        "rows_after_exact_dedup": int(len(after_exact)),
        "semantic_duplicates_removed": int(sem_dup_mask.sum()),
        "semantic_duplicate_source_pairs": pair_breakdown,
        "conflicting_order_ids_after_norm": conflicting_ids,
        "unique_orders_remaining": int(len(unique_orders)),
        "raw_utc_timestamp_rows": int(
            (raw_orders["created_at"].str.endswith("Z") | raw_orders["created_at"].str.endswith("+00:00")).sum()
        ),
    }
    return unique_orders, exact_dup_audit, semantic_dup_audit, stats


def reconcile_refunds(
    delivered_df: pd.DataFrame,
    refunds_raw_df: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, dict[str, Any]]:
    """Build audited refund_transactions ledger and 1-row-per-order orders_reconciled.

    Supports multiple legitimate refunds per parent order by aggregating per
    parent_order_id before left-joining to delivered orders (preventing fan-out).
    """
    ref = refunds_raw_df.copy()
    ref["refund_order_id"] = ref["order_id"]
    ref["parent_order_id"] = ref["refund_order_id"].str.replace(r"-R$", "", regex=True)
    ref["refund_created_at_ist"] = ensure_ist_once(ref["created_at_ist"])
    ref["refund_date_ist"] = ref["refund_created_at_ist"].dt.date
    ref["refund_hour_ist"] = ref["refund_created_at_ist"].dt.hour.astype("int32")
    ref["refund_gmv_signed"] = pd.to_numeric(ref["gmv"], errors="raise").astype("float64")
    ref["refund_amount"] = ref["refund_gmv_signed"].abs().astype("float64")
    ref["refund_discount"] = pd.to_numeric(ref["discount"], errors="raise").astype("float64")
    ref["refund_delivery_fee"] = pd.to_numeric(ref["delivery_fee"], errors="raise").astype("float64")

    # Join parent order attributes (guaranteed 1 row per delivered order_id)
    parent_cols = [
        "order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "created_at_ist",
        "order_date",
        "order_hour",
        "week_number",
        "is_night",
        "day_night_band",
        "is_post_launch",
        "launch_period",
        "gross_gmv",
        "discount",
        "delivery_fee",
        "experiment_group",
    ]
    parent_lookup = delivered_df[parent_cols].rename(
        columns={
            "order_id": "parent_order_id",
            "customer_id": "parent_customer_id",
            "store_id": "parent_store_id",
            "rider_id": "parent_rider_id",
            "city": "parent_city",
            "created_at_ist": "parent_created_at_ist",
            "order_date": "parent_order_date",
            "order_hour": "parent_order_hour",
            "week_number": "parent_week_number",
            "is_night": "parent_is_night",
            "day_night_band": "parent_day_night_band",
            "is_post_launch": "parent_is_post_launch",
            "launch_period": "parent_launch_period",
            "gross_gmv": "parent_gross_gmv",
            "discount": "parent_discount",
            "delivery_fee": "parent_delivery_fee",
            "experiment_group": "parent_experiment_group",
        }
    )

    refund_tx = ref.merge(parent_lookup, on="parent_order_id", how="left", validate="many_to_one")
    refund_tx["is_orphan_refund"] = refund_tx["parent_created_at_ist"].isna()
    refund_tx["refund_lag_hours"] = (
        refund_tx["refund_created_at_ist"] - refund_tx["parent_created_at_ist"]
    ).dt.total_seconds() / 3600.0
    refund_tx["spilled_past_observation_window"] = (
        refund_tx["refund_created_at_ist"] >= OBSERVATION_END_EXCLUSIVE_IST
    )

    refund_tx_is_night = refund_tx["refund_hour_ist"].isin(NIGHT_HOURS)
    refund_tx_is_post_launch = refund_tx["refund_created_at_ist"] >= LAUNCH_IST
    parent_is_night_bool = refund_tx["parent_is_night"].fillna(False).astype(bool)
    parent_is_post_launch_bool = refund_tx["parent_is_post_launch"].fillna(False).astype(bool)
    refund_tx["crossed_day_night_boundary"] = (~refund_tx["is_orphan_refund"]) & (
        refund_tx_is_night != parent_is_night_bool
    )
    refund_tx["crossed_launch_boundary"] = (~refund_tx["is_orphan_refund"]) & (
        refund_tx_is_post_launch != parent_is_post_launch_bool
    )

    # Order-level refund aggregation (safely handles >= 1 legitimate refund rows per parent order)
    agg = (
        refund_tx.loc[~refund_tx["is_orphan_refund"]]
        .groupby("parent_order_id", as_index=False)
        .agg(
            refund_count=("refund_order_id", "count"),
            refund_amount=("refund_amount", "sum"),
            refund_gmv_signed=("refund_gmv_signed", "sum"),
            refund_first_created_at_ist=("refund_created_at_ist", "min"),
            refund_last_created_at_ist=("refund_created_at_ist", "max"),
            refund_crossed_day_night_boundary=("crossed_day_night_boundary", "any"),
            refund_crossed_launch_boundary=("crossed_launch_boundary", "any"),
            refund_spilled_past_observation_window=("spilled_past_observation_window", "any"),
        )
    )
    agg["refund_amount"] = agg["refund_amount"].round(2)
    agg["refund_gmv_signed"] = agg["refund_gmv_signed"].round(2)

    # Transaction-level flags (comparing individual refund and parent cumulative total)
    cum_map = agg.set_index("parent_order_id")["refund_amount"]
    refund_tx["parent_total_refund_amount"] = refund_tx["parent_order_id"].map(cum_map)
    refund_tx["exceeds_parent_gmv"] = (~refund_tx["is_orphan_refund"]) & (
        refund_tx["parent_total_refund_amount"] > refund_tx["parent_gross_gmv"] + 0.01
    )
    refund_tx["refund_type"] = np.where(
        refund_tx["is_orphan_refund"],
        "orphan",
        np.where(
            (refund_tx["refund_amount"] - refund_tx["parent_gross_gmv"]).abs() < 0.01,
            "full",
            np.where(
                refund_tx["refund_amount"] > refund_tx["parent_gross_gmv"] + 0.01,
                "exceeds_parent",
                "partial",
            ),
        ),
    )

    keep_refund_cols = [
        "refund_order_id",
        "parent_order_id",
        "parent_customer_id",
        "parent_store_id",
        "parent_rider_id",
        "parent_city",
        "created_at_raw",
        "source_system",
        "city_raw",
        "is_utc_raw",
        "refund_created_at_ist",
        "refund_date_ist",
        "refund_hour_ist",
        "refund_gmv_signed",
        "refund_amount",
        "refund_discount",
        "refund_delivery_fee",
        "parent_created_at_ist",
        "parent_order_date",
        "parent_order_hour",
        "parent_week_number",
        "parent_is_night",
        "parent_day_night_band",
        "parent_is_post_launch",
        "parent_launch_period",
        "parent_gross_gmv",
        "parent_discount",
        "parent_delivery_fee",
        "parent_experiment_group",
        "refund_lag_hours",
        "refund_type",
        "is_orphan_refund",
        "exceeds_parent_gmv",
        "crossed_day_night_boundary",
        "crossed_launch_boundary",
        "spilled_past_observation_window",
    ]
    refund_transactions = refund_tx[keep_refund_cols].reset_index(drop=True)

    # Left-join aggregated refunds to delivered orders (guarantees 1 row per delivered order!)
    orders_reconciled = delivered_df.merge(
        agg.rename(columns={"parent_order_id": "order_id"}),
        on="order_id",
        how="left",
        validate="one_to_one",
    )
    orders_reconciled["refund_count"] = orders_reconciled["refund_count"].fillna(0).astype("int32")
    orders_reconciled["has_refund"] = orders_reconciled["refund_count"] > 0
    orders_reconciled["refund_amount"] = orders_reconciled["refund_amount"].fillna(0.0).round(2)
    orders_reconciled["refund_gmv_signed"] = orders_reconciled["refund_gmv_signed"].fillna(0.0).round(2)
    orders_reconciled["net_gmv"] = (
        orders_reconciled["gross_gmv"] - orders_reconciled["refund_amount"]
    ).round(2)
    orders_reconciled["refund_crossed_day_night_boundary"] = (
        orders_reconciled["refund_crossed_day_night_boundary"].fillna(False).astype(bool)
    )
    orders_reconciled["refund_crossed_launch_boundary"] = (
        orders_reconciled["refund_crossed_launch_boundary"].fillna(False).astype(bool)
    )
    orders_reconciled["refund_spilled_past_observation_window"] = (
        orders_reconciled["refund_spilled_past_observation_window"].fillna(False).astype(bool)
    )
    orders_reconciled["refund_type"] = np.where(
        ~orders_reconciled["has_refund"],
        "none",
        np.where(
            (orders_reconciled["refund_amount"] - orders_reconciled["gross_gmv"]).abs() < 0.01,
            "full",
            np.where(
                orders_reconciled["refund_amount"] > orders_reconciled["gross_gmv"] + 0.01,
                "exceeds_parent",
                "partial",
            ),
        ),
    )

    stats = {
        "unique_refund_transactions": int(len(refund_transactions)),
        "reconciled_parent_orders_with_refund": int(orders_reconciled["has_refund"].sum()),
        "multi_refund_parent_orders": int((orders_reconciled["refund_count"] > 1).sum()),
        "orphan_refunds": int(refund_transactions["is_orphan_refund"].sum()),
        "refunds_exceeding_parent_gmv": int(refund_transactions["exceeds_parent_gmv"].sum()),
        "full_refunds": int((refund_transactions["refund_type"] == "full").sum()),
        "partial_refunds": int((refund_transactions["refund_type"] == "partial").sum()),
        "total_refund_amount_inr": round(float(refund_transactions["refund_amount"].sum()), 2),
        "total_refund_gmv_signed_inr": round(float(refund_transactions["refund_gmv_signed"].sum()), 2),
        "total_gross_gmv_inr": round(float(orders_reconciled["gross_gmv"].sum()), 2),
        "total_net_gmv_inr": round(float(orders_reconciled["net_gmv"].sum()), 2),
        "crossed_day_night_boundary_count": int(refund_transactions["crossed_day_night_boundary"].sum()),
        "crossed_launch_boundary_count": int(refund_transactions["crossed_launch_boundary"].sum()),
        "spilled_past_obs_window_count": int(refund_transactions["spilled_past_observation_window"].sum()),
        "parent_has_discount_count": int((refund_transactions["parent_discount"] > 0).sum()),
        "refund_lag_hours_min": round(float(refund_transactions["refund_lag_hours"].min()), 4)
        if len(refund_transactions)
        else None,
        "refund_lag_hours_median": round(float(refund_transactions["refund_lag_hours"].median()), 4)
        if len(refund_transactions)
        else None,
        "refund_lag_hours_max": round(float(refund_transactions["refund_lag_hours"].max()), 4)
        if len(refund_transactions)
        else None,
        "post_launch_refund_amount_by_parent_inr": round(
            float(refund_transactions.loc[parent_is_post_launch_bool, "refund_amount"].sum()),
            2,
        ),
        "post_launch_night_refund_count_by_parent": int(
            (parent_is_post_launch_bool & parent_is_night_bool).sum()
        ),
        "post_launch_day_refund_count_by_parent": int(
            (parent_is_post_launch_bool & (~parent_is_night_bool)).sum()
        ),
        "pre_launch_refund_count_by_parent": int(
            ((~refund_tx["is_orphan_refund"]) & (~parent_is_post_launch_bool)).sum()
        ),
    }
    return refund_transactions, orders_reconciled, stats


def build_store_night_calendar(
    stores_clean: pd.DataFrame,
    delivered_df: pd.DataFrame,
    night_store_cost_inr: float,
    start_ist: pd.Timestamp = LAUNCH_IST,
    end_exclusive_ist: pd.Timestamp = OBSERVATION_END_EXCLUSIVE_IST,
) -> pd.DataFrame:
    """Build complete store-night operating calendar including zero-order store-nights."""
    enabled_stores = stores_clean.loc[stores_clean["night_enabled"], ["store_id", "city", "night_enabled"]].copy()
    last_date_inclusive = (end_exclusive_ist - pd.Timedelta(days=1)).normalize()
    operating_dates = pd.date_range(start=start_ist.normalize(), end=last_date_inclusive, freq="D")

    spine = (
        enabled_stores.assign(_key=1)
        .merge(
            pd.DataFrame({"night_date": operating_dates.date, "_key": 1}),
            on="_key",
            how="inner",
        )
        .drop(columns=["_key"])
    )
    spine["week_number"] = (
        (pd.to_datetime(spine["night_date"]) - OBSERVATION_START_IST.tz_localize(None).normalize()).dt.days
        // 7
        + 1
    ).astype("int32")

    # Count delivered night orders per (store_id, order_date) within official post-launch window
    night_orders = delivered_df.loc[
        delivered_df["is_night"]
        & (delivered_df["created_at_ist"] >= start_ist)
        & (delivered_df["created_at_ist"] < end_exclusive_ist)
    ]
    counts = (
        night_orders.groupby(["store_id", "order_date"], as_index=False)
        .agg(delivered_night_order_count=("order_id", "count"))
        .rename(columns={"order_date": "night_date"})
    )

    calendar = spine.merge(counts, on=["store_id", "night_date"], how="left", validate="one_to_one")
    calendar["delivered_night_order_count"] = (
        calendar["delivered_night_order_count"].fillna(0).astype("int32")
    )
    calendar["has_zero_orders"] = calendar["delivered_night_order_count"] == 0
    calendar["fixed_store_night_cost_inr"] = float(night_store_cost_inr)
    calendar["fixed_cost_per_order_inr"] = np.where(
        calendar["delivered_night_order_count"] > 0,
        calendar["fixed_store_night_cost_inr"] / calendar["delivered_night_order_count"],
        np.nan,
    )
    return calendar.sort_values(["night_date", "store_id"]).reset_index(drop=True)


def run_cleaning_pipeline() -> dict[str, Any]:
    """Execute full Phase 2 cleaning pipeline and save Parquet, DuckDB, and audit outputs."""
    PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # 0. Verify raw SHA-256 baseline before reading
    pre_hashes = {name: sha256_file(RAW_DIR / name) for name in ALL_RAW_FILES}

    # 1. Load reference documentation & dimensions
    cost_sheet = json.loads((RAW_DIR / "cost_sheet.json").read_text(encoding="utf-8"))
    gross_margin_rate = float(cost_sheet["gross_margin_on_goods"])
    packaging_cost_inr = float(cost_sheet["packaging_cost_per_order"])
    night_store_cost_inr = float(cost_sheet["night_store_cost_per_store_per_night_inr"])

    raw_orders = pd.read_csv(RAW_DIR / "orders.csv", dtype=str, keep_default_na=False)
    customers_raw = pd.read_csv(RAW_DIR / "customers.csv", dtype=str, keep_default_na=False)
    stores_raw = pd.read_csv(RAW_DIR / "stores.csv", dtype=str, keep_default_na=False)
    riders_raw = pd.read_csv(RAW_DIR / "riders.csv", dtype=str, keep_default_na=False)
    exp_raw = pd.read_csv(RAW_DIR / "experiment_assignment.csv", dtype=str, keep_default_na=False)
    rider_cost_raw = pd.read_csv(RAW_DIR / "cost_rider_by_hour.csv", dtype=str, keep_default_na=False)

    # Clean dimensions
    customers_dim = customers_raw.copy()
    customers_dim["city"] = standardize_city(customers_dim["city"], strict=True)
    customers_dim["signup_date"] = pd.to_datetime(customers_dim["signup_date"], errors="raise").dt.date

    stores_clean = stores_raw.copy()
    stores_clean["city"] = standardize_city(stores_clean["city"], strict=True)
    stores_clean["night_enabled"] = stores_clean["night_enabled"].str.lower().map({"true": True, "false": False})
    if stores_clean["night_enabled"].isna().any():
        raise ValueError("Invalid boolean in stores.night_enabled")
    stores_clean["night_enabled"] = stores_clean["night_enabled"].astype(bool)

    riders_clean = riders_raw.copy()
    riders_clean["city"] = standardize_city(riders_clean["city"], strict=True)

    # Validate experiment assignments (1 row per customer max, known labels only)
    if not exp_raw["customer_id"].is_unique:
        raise ValueError("Duplicate customer_id found in experiment_assignment.csv")
    valid_groups = {"control", "free_delivery"}
    bad_groups = set(exp_raw["experiment_group"].unique()) - valid_groups
    if bad_groups:
        raise ValueError(f"Unexpected experiment_group labels: {bad_groups}")

    exp_clean = exp_raw.copy()
    exp_clean["assigned_at"] = pd.to_datetime(exp_clean["assigned_at"], errors="raise").dt.date
    exp_clean = exp_clean.merge(
        customers_dim[["customer_id", "city"]],
        on="customer_id",
        how="left",
        validate="one_to_one",
    )

    # Clean hourly rider cost lookup
    rider_cost_clean = rider_cost_raw.copy()
    rider_cost_clean["hour"] = pd.to_numeric(rider_cost_clean["hour"], errors="raise").astype("int32")
    rider_cost_clean["rider_cost_per_order"] = pd.to_numeric(
        rider_cost_clean["rider_cost_per_order"], errors="raise"
    ).astype("float64")
    rider_cost_clean["is_night_hour"] = rider_cost_clean["hour"].isin(NIGHT_HOURS)
    rider_cost_clean = rider_cost_clean.sort_values("hour").reset_index(drop=True)

    # 2. Deduplicate orders (exact first, then semantic city/tz variants)
    unique_orders, exact_dup_audit, semantic_dup_audit, dedup_stats = deduplicate_orders(raw_orders)

    # 3. Separate test orders, refunds, cancelled orders, and delivered orders
    is_test_bool = unique_orders["is_test"].str.lower() == "true"
    test_audit = unique_orders.loc[is_test_bool].copy()
    test_audit["exclusion_stage"] = "step_3_test_exclusion"
    test_audit["exclusion_reason"] = "is_test_true_qa_order"

    non_test = unique_orders.loc[~is_test_bool].copy()

    is_refund = non_test["status"] == "REFUNDED"
    is_cancelled = non_test["status"] == "CANCELLED"
    is_delivered = non_test["status"] == "DELIVERED"
    is_other = (~is_refund) & (~is_cancelled) & (~is_delivered)
    if is_other.any():
        raise ValueError(f"Unexpected order status values: {non_test.loc[is_other, 'status'].unique().tolist()}")

    refunds_raw_unique = non_test.loc[is_refund].copy()
    cancelled_audit = non_test.loc[is_cancelled].copy()
    cancelled_audit["exclusion_stage"] = "step_4_cancelled_exclusion"
    cancelled_audit["exclusion_reason"] = "status_cancelled_excluded_from_delivered_kpis"

    # Check raw refund monetary totals at every stage for audit
    raw_ref_mask = raw_orders["order_id"].str.endswith("-R")
    raw_refund_rows = int(raw_ref_mask.sum())
    raw_refund_gmv_sum = round(float(pd.to_numeric(raw_orders.loc[raw_ref_mask, "gmv"]).sum()), 2)
    exact_dup_refund_rows = int(exact_dup_audit["order_id"].str.endswith("-R").sum())
    exact_dup_refund_gmv_sum = round(
        float(pd.to_numeric(exact_dup_audit.loc[exact_dup_audit["order_id"].str.endswith("-R"), "gmv"]).sum()),
        2,
    )
    sem_dup_refund_rows = int(semantic_dup_audit["order_id"].str.endswith("-R").sum())
    sem_dup_refund_gmv_sum = round(
        float(pd.to_numeric(semantic_dup_audit.loc[semantic_dup_audit["order_id"].str.endswith("-R"), "gmv"]).sum()),
        2,
    )

    # 4. Build cleaned delivered orders table with derived analytical columns
    deliv = non_test.loc[is_delivered].copy()
    deliv["gross_gmv"] = pd.to_numeric(deliv["gmv"], errors="raise").astype("float64")
    deliv["discount"] = pd.to_numeric(deliv["discount"], errors="raise").astype("float64")
    deliv["delivery_fee"] = pd.to_numeric(deliv["delivery_fee"], errors="raise").astype("float64")
    deliv["promo_code"] = deliv["promo_code"].replace("", np.nan)
    deliv["promised_minutes"] = pd.to_numeric(deliv["promised_minutes"], errors="raise").astype("int32")
    deliv["delivered_minutes"] = pd.to_numeric(deliv["delivered_minutes"].replace("", np.nan), errors="raise").astype(
        "float64"
    )
    deliv["delivery_delay_minutes"] = deliv["delivered_minutes"] - deliv["promised_minutes"]
    deliv["is_on_time"] = deliv["delivered_minutes"] <= deliv["promised_minutes"]

    # Derive time & period features from verified IST timestamp
    time_feats = derive_time_features(deliv["created_at_ist"])
    deliv = pd.concat([deliv, time_feats], axis=1)

    # Verify observation window strictly matches [2026-08-03 00:00 IST, 2026-11-23 00:00 IST)
    out_of_window = (deliv["created_at_ist"] < OBSERVATION_START_IST) | (
        deliv["created_at_ist"] >= OBSERVATION_END_EXCLUSIVE_IST
    )
    if out_of_window.any():
        raise ValueError(f"Found {int(out_of_window.sum())} delivered orders outside the 16-week window!")

    # Join store night_enabled, experiment_group, and hourly rider cost (validate cardinality!)
    deliv = deliv.merge(
        stores_clean[["store_id", "night_enabled"]].rename(columns={"night_enabled": "night_enabled_store"}),
        on="store_id",
        how="left",
        validate="many_to_one",
    )
    deliv = deliv.merge(
        exp_clean[["customer_id", "experiment_group"]],
        on="customer_id",
        how="left",
        validate="many_to_one",
    )
    deliv = deliv.merge(
        rider_cost_clean[["hour", "rider_cost_per_order"]].rename(columns={"hour": "order_hour"}),
        on="order_hour",
        how="left",
        validate="many_to_one",
    )

    # Official formula fields (pre-refund; final contribution margin deferred to Phase 3)
    deliv["packaging_cost"] = packaging_cost_inr
    deliv["official_net_revenue_pre_refund"] = (
        gross_margin_rate * (deliv["gross_gmv"] - deliv["discount"]) + deliv["delivery_fee"]
    ).round(6)

    delivered_cols = [
        "order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "city_raw",
        "night_enabled_store",
        "created_at_raw",
        "source_system",
        "is_utc_raw",
        "created_at_ist",
        "order_date",
        "order_hour",
        "day_of_week",
        "day_of_week_num",
        "week_number",
        "is_night",
        "day_night_band",
        "is_post_launch",
        "launch_period",
        "status",
        "gross_gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
        "delivery_delay_minutes",
        "is_on_time",
        "experiment_group",
        "rider_cost_per_order",
        "packaging_cost",
        "official_net_revenue_pre_refund",
    ]
    orders_delivered_clean = deliv[delivered_cols].reset_index(drop=True)

    # 5. Reconcile refunds to original delivered orders
    refund_transactions, orders_reconciled, refund_stats = reconcile_refunds(
        orders_delivered_clean, refunds_raw_unique
    )

    # 6. Build complete night store operating calendar (56 nights x 16 enabled stores = 896)
    night_store_calendar = build_store_night_calendar(
        stores_clean=stores_clean,
        delivered_df=orders_delivered_clean,
        night_store_cost_inr=night_store_cost_inr,
    )

    # 7. Enrich customers_clean and experiment_assignments_clean with order flags (keeping ALL 42,000 users!)
    cust_order_counts = (
        orders_delivered_clean.groupby("customer_id", as_index=False)
        .agg(delivered_order_count=("order_id", "count"))
    )
    post_night_cust_counts = (
        orders_delivered_clean.loc[orders_delivered_clean["is_post_launch"] & orders_delivered_clean["is_night"]]
        .groupby("customer_id", as_index=False)
        .agg(post_launch_night_delivered_orders=("order_id", "count"))
    )

    customers_clean = (
        customers_dim.merge(
            exp_clean[["customer_id", "experiment_group", "assigned_at"]],
            on="customer_id",
            how="left",
            validate="one_to_one",
        )
        .merge(cust_order_counts, on="customer_id", how="left", validate="one_to_one")
    )
    customers_clean["delivered_order_count"] = (
        customers_clean["delivered_order_count"].fillna(0).astype("int32")
    )
    customers_clean["has_delivered_order"] = customers_clean["delivered_order_count"] > 0

    experiment_assignments_clean = (
        exp_clean.merge(cust_order_counts, on="customer_id", how="left", validate="one_to_one")
        .merge(post_night_cust_counts, on="customer_id", how="left", validate="one_to_one")
    )
    experiment_assignments_clean["delivered_order_count"] = (
        experiment_assignments_clean["delivered_order_count"].fillna(0).astype("int32")
    )
    experiment_assignments_clean["post_launch_night_delivered_orders"] = (
        experiment_assignments_clean["post_launch_night_delivered_orders"].fillna(0).astype("int32")
    )
    experiment_assignments_clean["has_any_delivered_order"] = (
        experiment_assignments_clean["delivered_order_count"] > 0
    )
    experiment_assignments_clean["has_post_launch_night_delivered_order"] = (
        experiment_assignments_clean["post_launch_night_delivered_orders"] > 0
    )

    # 8. Build excluded/quarantined audit table (zero silent drops!)
    audit_cols = [
        "_raw_row_num",
        "order_id",
        "customer_id",
        "store_id",
        "rider_id",
        "city",
        "created_at",
        "source_system",
        "status",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
        "is_test",
        "exclusion_stage",
        "exclusion_reason",
    ]
    # Restore raw string city/created_at for exact_dup_audit consistency
    orders_excluded_audit = pd.concat(
        [
            exact_dup_audit.assign(city=exact_dup_audit["city"], created_at=exact_dup_audit["created_at"])[audit_cols],
            semantic_dup_audit.assign(city=semantic_dup_audit["city_raw"], created_at=semantic_dup_audit["created_at_raw"])[audit_cols],
            test_audit.assign(city=test_audit["city_raw"], created_at=test_audit["created_at_raw"])[audit_cols],
            cancelled_audit.assign(city=cancelled_audit["city_raw"], created_at=cancelled_audit["created_at_raw"])[audit_cols],
        ],
        ignore_index=True,
    ).rename(columns={"_raw_row_num": "raw_row_num"})

    # 9. Verify exact row reconciliation before writing
    reconciled_raw_total = (
        len(orders_excluded_audit) + len(refund_transactions) + len(orders_delivered_clean)
    )
    if reconciled_raw_total != len(raw_orders):
        raise AssertionError(
            f"Row reconciliation failed! {reconciled_raw_total} != {len(raw_orders)}"
        )

    # 10. Save all 10 Parquet tables
    tables: dict[str, pd.DataFrame] = {
        "orders_delivered_clean": orders_delivered_clean,
        "refund_transactions": refund_transactions,
        "orders_reconciled": orders_reconciled,
        "customers_clean": customers_clean,
        "stores_clean": stores_clean,
        "riders_clean": riders_clean,
        "experiment_assignments_clean": experiment_assignments_clean,
        "cost_rider_by_hour_clean": rider_cost_clean,
        "night_store_calendar": night_store_calendar,
        "orders_excluded_audit": orders_excluded_audit,
    }
    parquet_paths: dict[str, str] = {}
    for name, df in tables.items():
        out_path = PROCESSED_DIR / f"{name}.parquet"
        df.to_parquet(out_path, index=False)
        parquet_paths[name] = str(out_path.relative_to(ROOT_DIR))

    # 11. Build DuckDB analytical database from Parquet files
    if DUCKDB_PATH.exists():
        DUCKDB_PATH.unlink()
    con = duckdb.connect(str(DUCKDB_PATH))
    try:
        con.execute(f"SET TimeZone = '{IST_TZ}';")
        for name in tables:
            p_path = str((PROCESSED_DIR / f"{name}.parquet").resolve()).replace("\\", "/")
            con.execute(
                f"CREATE TABLE {name} AS SELECT * FROM read_parquet('{p_path}');"
            )
        duckdb_row_counts = {
            name: int(con.execute(f"SELECT COUNT(*) FROM {name}").fetchone()[0])
            for name in tables
        }
    finally:
        con.close()

    # 12. Verify raw file hashes unchanged after execution
    post_hashes = {name: sha256_file(RAW_DIR / name) for name in ALL_RAW_FILES}
    raw_unchanged = pre_hashes == post_hashes
    if not raw_unchanged:
        raise RuntimeError("RAW DATA INTEGRITY VIOLATION: checksum changed during pipeline!")

    # 13. Save structured cleaning_audit.csv and cleaning_summary.json
    audit_rows = [
        {
            "step_order": 0,
            "stage": "raw_input",
            "category": "orders.csv raw rows",
            "row_delta": len(raw_orders),
            "running_total": len(raw_orders),
            "disposition": "Loaded read-only as raw strings",
            "notes": f"Includes {dedup_stats['raw_utc_timestamp_rows']} UTC ('Z') timestamps from legacy_pos",
        },
        {
            "step_order": 1,
            "stage": "step_1_exact_dedup",
            "category": "Exact duplicate rows removed (all 15 cols)",
            "row_delta": -len(exact_dup_audit),
            "running_total": len(raw_orders) - len(exact_dup_audit),
            "disposition": "Moved to orders_excluded_audit",
            "notes": f"Includes {exact_dup_refund_rows} duplicate refund (-R) rows ({exact_dup_refund_gmv_sum:,.2f} INR)",
        },
        {
            "step_order": 2,
            "stage": "step_2_semantic_dedup",
            "category": "Semantic duplicate order_ids removed (city/tz variants)",
            "row_delta": -len(semantic_dup_audit),
            "running_total": len(raw_orders) - len(exact_dup_audit) - len(semantic_dup_audit),
            "disposition": "Moved to orders_excluded_audit",
            "notes": (
                f"0 conflicting fields remain after city+IST norm; includes {sem_dup_refund_rows} "
                f"duplicate refund (-R) rows ({sem_dup_refund_gmv_sum:,.2f} INR); pairs={dedup_stats['semantic_duplicate_source_pairs']}"
            ),
        },
        {
            "step_order": 3,
            "stage": "step_3_test_exclusion",
            "category": "Verified test orders excluded (is_test = True)",
            "row_delta": -len(test_audit),
            "running_total": len(raw_orders) - len(exact_dup_audit) - len(semantic_dup_audit) - len(test_audit),
            "disposition": "Moved to orders_excluded_audit",
            "notes": f"All use customer_id={sorted(test_audit['customer_id'].unique().tolist())}, gmv=1.0",
        },
        {
            "step_order": 4,
            "stage": "step_4_cancelled_exclusion",
            "category": "Cancelled orders excluded from delivered metrics",
            "row_delta": -len(cancelled_audit),
            "running_total": len(refund_transactions) + len(orders_delivered_clean),
            "disposition": "Moved to orders_excluded_audit",
            "notes": "Retained separately for cancellation rate / funnel auditing",
        },
        {
            "step_order": 5,
            "stage": "step_5_refund_separation",
            "category": "Legitimate refund (-R) records preserved in separate ledger",
            "row_delta": -len(refund_transactions),
            "running_total": len(orders_delivered_clean),
            "disposition": "Saved to refund_transactions & reconciled into orders_reconciled",
            "notes": f"0 orphan refunds; total refund amount = INR {refund_stats['total_refund_amount_inr']:,.2f}",
        },
        {
            "step_order": 6,
            "stage": "final_delivered",
            "category": "Final valid delivered orders",
            "row_delta": len(orders_delivered_clean),
            "running_total": len(orders_delivered_clean),
            "disposition": "Saved to orders_delivered_clean & orders_reconciled (1 row/order)",
            "notes": (
                f"Observation window: [{OBSERVATION_START_IST.isoformat()}, {OBSERVATION_END_EXCLUSIVE_IST.isoformat()}); "
                f"pre-launch={int((~orders_delivered_clean['is_post_launch']).sum())}, "
                f"post-launch={int(orders_delivered_clean['is_post_launch'].sum())}"
            ),
        },
    ]
    pd.DataFrame(audit_rows).to_csv(REPORTS_DIR / "cleaning_audit.csv", index=False, encoding="utf-8")

    # Gather summary metrics (STRICTLY cleaning & reconciliation — NO Q2-Q9/Q12 KPI answers!)
    exp_counts = {
        str(k): int(v) for k, v in experiment_assignments_clean["experiment_group"].value_counts().items()
    }
    exp_zero_orders = {
        str(k): int(v)
        for k, v in experiment_assignments_clean.loc[
            ~experiment_assignments_clean["has_any_delivered_order"], "experiment_group"
        ]
        .value_counts()
        .items()
    }

    summary = {
        "pipeline_status": "SUCCESS",
        "raw_files_unchanged": raw_unchanged,
        "raw_sha256_manifest": post_hashes,
        "cost_sheet": cost_sheet,
        "observation_window": {
            "start_ist": OBSERVATION_START_IST.isoformat(),
            "launch_ist": LAUNCH_IST.isoformat(),
            "end_exclusive_ist": OBSERVATION_END_EXCLUSIVE_IST.isoformat(),
            "delivered_min_ist": orders_delivered_clean["created_at_ist"].min().isoformat(),
            "delivered_max_ist": orders_delivered_clean["created_at_ist"].max().isoformat(),
            "expected_pre_launch_days": EXPECTED_PRE_LAUNCH_DAYS,
            "expected_post_launch_nights": EXPECTED_POST_LAUNCH_NIGHTS,
        },
        "deduplication": dedup_stats,
        "exclusions": {
            "exact_duplicate_rows": int(len(exact_dup_audit)),
            "semantic_duplicate_rows": int(len(semantic_dup_audit)),
            "test_orders_unique_rows": int(len(test_audit)),
            "cancelled_orders_unique_rows": int(len(cancelled_audit)),
            "total_excluded_audit_rows": int(len(orders_excluded_audit)),
        },
        "refund_reconciliation": {
            "raw_refund_rows": raw_refund_rows,
            "raw_refund_gmv_signed_inr": raw_refund_gmv_sum,
            "exact_dup_refund_rows_removed": exact_dup_refund_rows,
            "exact_dup_refund_gmv_removed_inr": exact_dup_refund_gmv_sum,
            "semantic_dup_refund_rows_removed": sem_dup_refund_rows,
            "semantic_dup_refund_gmv_removed_inr": sem_dup_refund_gmv_sum,
            "total_dup_refund_inflation_prevented_inr": round(
                abs(raw_refund_gmv_sum) - refund_stats["total_refund_amount_inr"], 2
            ),
            **refund_stats,
        },
        "delivered_orders": {
            "final_valid_delivered_orders": int(len(orders_delivered_clean)),
            "unique_order_ids": int(orders_delivered_clean["order_id"].nunique()),
            "pre_launch_rows": int((~orders_delivered_clean["is_post_launch"]).sum()),
            "post_launch_rows": int(orders_delivered_clean["is_post_launch"].sum()),
            "utc_converted_rows": int(orders_delivered_clean["is_utc_raw"].sum()),
            "city_standardized_rows": int((~orders_delivered_clean["city_raw"].isin(CANONICAL_CITIES)).sum()),
            "total_discount_inr": round(float(orders_delivered_clean["discount"].sum()), 2),
            "total_delivery_fee_inr": round(float(orders_delivered_clean["delivery_fee"].sum()), 2),
            "total_official_net_revenue_pre_refund_inr": round(
                float(orders_delivered_clean["official_net_revenue_pre_refund"].sum()), 2
            ),
            "check_reconciled_to_raw_rows": reconciled_raw_total == len(raw_orders),
        },
        "store_night_calendar": {
            "night_enabled_stores": int(stores_clean["night_enabled"].sum()),
            "operating_nights": EXPECTED_POST_LAUNCH_NIGHTS,
            "total_store_nights": int(len(night_store_calendar)),
            "active_store_nights": int((~night_store_calendar["has_zero_orders"]).sum()),
            "zero_order_store_nights": int(night_store_calendar["has_zero_orders"].sum()),
            "total_fixed_night_store_cost_inr": round(
                float(night_store_calendar["fixed_store_night_cost_inr"].sum()), 2
            ),
        },
        "experiment_assignments": {
            "total_assigned_users": int(len(experiment_assignments_clean)),
            "unique_assigned_users": int(experiment_assignments_clean["customer_id"].nunique()),
            "group_counts": exp_counts,
            "zero_delivered_order_users_by_group": exp_zero_orders,
            "total_zero_delivered_order_users": int(
                (~experiment_assignments_clean["has_any_delivered_order"]).sum()
            ),
        },
        "table_row_counts_duckdb": duckdb_row_counts,
        "parquet_files": parquet_paths,
        "duckdb_path": str(DUCKDB_PATH.relative_to(ROOT_DIR)),
    }
    (REPORTS_DIR / "cleaning_summary.json").write_text(
        json.dumps(summary, indent=2, default=str), encoding="utf-8"
    )

    print("=== NightOwl Intelligence — Phase 2 Cleaning Pipeline Complete ===")
    print(f"  Raw orders rows                  : {len(raw_orders):,}")
    print(f"  - Exact duplicates removed       : {len(exact_dup_audit):,}")
    print(f"  - Semantic duplicates removed    : {len(semantic_dup_audit):,}")
    print(f"  - Test orders excluded           : {len(test_audit):,}")
    print(f"  - Cancelled orders excluded      : {len(cancelled_audit):,}")
    print(f"  - Legitimate refunds preserved   : {len(refund_transactions):,} (INR {refund_stats['total_refund_amount_inr']:,.2f})")
    print(f"  = Final valid delivered orders   : {len(orders_delivered_clean):,}")
    print(f"  Reconciliation sum == raw        : {reconciled_raw_total == len(raw_orders)}")
    print(f"  Store-night calendar rows        : {len(night_store_calendar):,} (zero-order: {int(night_store_calendar['has_zero_orders'].sum())})")
    print(f"  DuckDB database written          : {DUCKDB_PATH}")
    print(f"  Raw files unchanged (9/9 SHA256) : {raw_unchanged}")
    return summary


if __name__ == "__main__":
    run_cleaning_pipeline()
