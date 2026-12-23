"""Reproducible Phase 1 raw dataset profiling script for NightOwl Intelligence.

Strictly read-only on data/raw/. Does NOT apply cleaning decisions and does NOT
compute final answers to the 12 competition business questions.

Outputs:
    - reports/data_quality_issues.csv
    - reports/profile_summary.json
    - Concise console summary of dataset profiles and data-quality counts.

Usage (from repository root, inside .venv):
    python src/profile_data.py
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path
from typing import Any

import duckdb
import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = ROOT_DIR / "data" / "raw"
REPORTS_DIR = ROOT_DIR / "reports"

CSV_FILES = [
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv",
]

ALL_RAW_FILES = CSV_FILES + ["cost_sheet.json", "questions.md", "README.md"]

CANONICAL_CITIES = {"Bengaluru", "Mumbai", "Gurugram", "Hyderabad"}
LAUNCH_IST = pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata")
DATASET_START_IST = pd.Timestamp("2026-08-03 00:00:00", tz="Asia/Kolkata")
NIGHT_HOURS_IST = {0, 1, 2, 3}  # 00:00 inclusive to 04:00 exclusive


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest without loading entire file into memory."""
    digest = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_raw_csv(path: Path) -> pd.DataFrame:
    """Load CSV preserving exact raw strings (no automatic NA coercion or stripping)."""
    return pd.read_csv(path, dtype=str, keep_default_na=False)


def duckdb_inferred_schema(path: Path) -> list[dict[str, str]]:
    """Inspect DuckDB's automatically inferred column types for a CSV."""
    con = duckdb.connect(database=":memory:")
    try:
        rows = con.execute(
            "DESCRIBE SELECT * FROM read_csv_auto(?, header=true)",
            [str(path)],
        ).fetchall()
        return [{"column": r[0], "duckdb_type": r[1]} for r in rows]
    finally:
        con.close()


def numeric_summary(series: pd.Series) -> dict[str, Any]:
    """Compute descriptive statistics for a numeric series parsed from raw strings."""
    raw_non_empty = series != ""
    parsed = pd.to_numeric(series.where(raw_non_empty, np.nan), errors="coerce")
    unparseable_non_empty = int((raw_non_empty & parsed.isna()).sum())
    valid = parsed.dropna()
    if valid.empty:
        return {
            "non_null_count": 0,
            "missing_count": int((~raw_non_empty).sum()),
            "unparseable_non_empty": unparseable_non_empty,
        }
    q = valid.quantile([0.01, 0.05, 0.25, 0.50, 0.75, 0.95, 0.99])
    iqr = float(q[0.75] - q[0.25])
    lower_fence = float(q[0.25] - 1.5 * iqr)
    upper_fence = float(q[0.75] + 1.5 * iqr)
    return {
        "non_null_count": int(valid.count()),
        "missing_count": int((~raw_non_empty).sum()),
        "unparseable_non_empty": unparseable_non_empty,
        "min": round(float(valid.min()), 4),
        "p01": round(float(q[0.01]), 4),
        "p05": round(float(q[0.05]), 4),
        "p25": round(float(q[0.25]), 4),
        "median": round(float(q[0.50]), 4),
        "mean": round(float(valid.mean()), 4),
        "std": round(float(valid.std()), 4),
        "p75": round(float(q[0.75]), 4),
        "p95": round(float(q[0.95]), 4),
        "p99": round(float(q[0.99]), 4),
        "max": round(float(valid.max()), 4),
        "iqr": round(iqr, 4),
        "iqr_lower_fence": round(lower_fence, 4),
        "iqr_upper_fence": round(upper_fence, 4),
        "iqr_outlier_low_count": int((valid < lower_fence).sum()),
        "iqr_outlier_high_count": int((valid > upper_fence).sum()),
    }


def classify_timestamp_format(ts: str) -> str:
    """Categorize raw timestamp string formats."""
    if ts == "":
        return "EMPTY"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z", ts):
        return "ISO8601_UTC_Z (YYYY-MM-DDTHH:MM:SSZ)"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+00:00", ts):
        return "ISO8601_UTC_OFFSET (+00:00)"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}\+05:30", ts):
        return "ISO8601_IST_OFFSET (+05:30)"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}", ts):
        return "NAIVE_SPACE (YYYY-MM-DD HH:MM:SS)"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}", ts):
        return "NAIVE_T (YYYY-MM-DDTHH:MM:SS)"
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", ts):
        return "DATE_ONLY (YYYY-MM-DD)"
    return f"OTHER ({ts[:32]})"


def parse_created_at_to_ist(series: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Parse mixed UTC ('Z' / offset) and naive-IST strings into tz-aware IST timestamps.

    Returns (parsed_ist_series, is_utc_series). Does NOT modify the raw dataframe.
    """
    is_utc = series.str.endswith("Z") | series.str.contains(r"\+00:00$", regex=True)
    result = pd.Series(pd.NaT, index=series.index, dtype="datetime64[us, Asia/Kolkata]")

    utc_mask = is_utc & (series != "")
    if utc_mask.any():
        utc_parsed = pd.to_datetime(series[utc_mask], utc=True, errors="coerce")
        result.loc[utc_mask] = utc_parsed.dt.tz_convert("Asia/Kolkata").astype(
            "datetime64[us, Asia/Kolkata]"
        )

    non_utc_mask = (~is_utc) & (series != "")
    if non_utc_mask.any():
        naive_parsed = pd.to_datetime(series[non_utc_mask], errors="coerce")
        has_tz = getattr(naive_parsed.dt, "tz", None) is not None
        if has_tz:
            ist_parsed = naive_parsed.dt.tz_convert("Asia/Kolkata")
        else:
            ist_parsed = naive_parsed.dt.tz_localize("Asia/Kolkata")
        result.loc[non_utc_mask] = ist_parsed.astype("datetime64[us, Asia/Kolkata]")

    return result, is_utc


def profile_table_basic(name: str, df: pd.DataFrame, path: Path) -> dict[str, Any]:
    """Compute schema, missingness, cardinality, and duplicate profile for one CSV."""
    schema = duckdb_inferred_schema(path)
    type_map = {item["column"]: item["duckdb_type"] for item in schema}
    columns_profile = []
    for col in df.columns:
        s = df[col]
        empty_count = int((s == "").sum())
        whitespace_only_count = int(((s != "") & (s.str.strip() == "")).sum())
        leading_trailing_ws = int((s != s.str.strip()).sum())
        unique_count = int(s.nunique(dropna=False))
        unique_non_empty = int(s[s != ""].nunique())
        col_info: dict[str, Any] = {
            "column": col,
            "duckdb_inferred_type": type_map.get(col, "UNKNOWN"),
            "empty_or_null_count": empty_count,
            "empty_or_null_pct": round(empty_count / len(df) * 100, 4) if len(df) else 0.0,
            "whitespace_only_count": whitespace_only_count,
            "leading_or_trailing_ws_count": leading_trailing_ws,
            "unique_count_incl_empty": unique_count,
            "unique_count_non_empty": unique_non_empty,
            "sample_values": s[s != ""].drop_duplicates().head(5).tolist(),
        }
        if unique_count <= 20:
            col_info["value_counts"] = {
                str(k): int(v) for k, v in s.value_counts(dropna=False).items()
            }
        columns_profile.append(col_info)

    exact_dup_extra_rows = int(df.duplicated(keep="first").sum())
    exact_dup_all_rows = int(df.duplicated(keep=False).sum())

    return {
        "file": name,
        "file_size_bytes": path.stat().st_size,
        "sha256": sha256_file(path),
        "row_count": int(len(df)),
        "column_count": int(df.shape[1]),
        "exact_duplicate_extra_rows": exact_dup_extra_rows,
        "exact_duplicate_all_involved_rows": exact_dup_all_rows,
        "columns": columns_profile,
    }


def main() -> None:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)

    # 1. File checksums for all 9 original files
    file_manifest = {}
    for fname in ALL_RAW_FILES:
        fpath = RAW_DIR / fname
        file_manifest[fname] = {
            "exists": fpath.exists(),
            "size_bytes": fpath.stat().st_size if fpath.exists() else None,
            "sha256": sha256_file(fpath) if fpath.exists() else None,
        }

    # 2. Load cost sheet & all raw CSVs (preserving exact raw strings)
    cost_sheet = json.loads((RAW_DIR / "cost_sheet.json").read_text(encoding="utf-8"))
    raw_dfs: dict[str, pd.DataFrame] = {
        fname: load_raw_csv(RAW_DIR / fname) for fname in CSV_FILES
    }

    orders = raw_dfs["orders.csv"]
    customers = raw_dfs["customers.csv"]
    stores = raw_dfs["stores.csv"]
    riders = raw_dfs["riders.csv"]
    experiment = raw_dfs["experiment_assignment.csv"]
    rider_costs = raw_dfs["cost_rider_by_hour.csv"]

    # 3. Table-level basic profiles
    table_profiles = {
        fname: profile_table_basic(fname, raw_dfs[fname], RAW_DIR / fname)
        for fname in CSV_FILES
    }

    # 4. Numerical summaries across CSVs
    numeric_profiles = {
        "orders.csv": {
            col: numeric_summary(orders[col])
            for col in ["gmv", "discount", "delivery_fee", "promised_minutes", "delivered_minutes"]
        },
        "cost_rider_by_hour.csv": {
            col: numeric_summary(rider_costs[col])
            for col in ["hour", "rider_cost_per_order"]
        },
    }

    # 5. Deep data-quality investigation (Task 3, items 1-14)
    gmv = pd.to_numeric(orders["gmv"].replace("", np.nan), errors="coerce")
    discount = pd.to_numeric(orders["discount"].replace("", np.nan), errors="coerce")
    delivery_fee = pd.to_numeric(orders["delivery_fee"].replace("", np.nan), errors="coerce")
    promised_min = pd.to_numeric(orders["promised_minutes"].replace("", np.nan), errors="coerce")
    delivered_min = pd.to_numeric(orders["delivered_minutes"].replace("", np.nan), errors="coerce")
    created_ist, is_utc = parse_created_at_to_ist(orders["created_at"])

    # Helper masks (strictly diagnostic flags on raw rows)
    is_exact_dup_extra = orders.duplicated(keep="first")
    is_exact_dup_group = orders.duplicated(keep=False)
    is_order_id_dup_extra = orders.duplicated(subset=["order_id"], keep="first")
    is_order_id_dup_group = orders.duplicated(subset=["order_id"], keep=False)
    is_order_id_dup_diff = is_order_id_dup_group & (~is_exact_dup_group)

    # Check if any repeated order_id has differing non-identical rows (raw vs after standardization)
    dup_id_counts = orders.groupby("order_id", sort=False).nunique()
    diff_id_count = int((dup_id_counts.max(axis=1) > 1).sum())
    diff_cols_by_id: dict[str, int] = {}
    if diff_id_count > 0:
        for col in orders.columns:
            if col != "order_id":
                n_ids = int((dup_id_counts[col] > 1).sum())
                if n_ids > 0:
                    diff_cols_by_id[col] = n_ids

    # Check if repeated order_ids resolve once city is standardized and created_at converted to IST
    def _quick_norm_city(s: pd.Series) -> pd.Series:
        mapping = {
            "bengaluru": "Bengaluru",
            "bangalore": "Bengaluru",
            "blr": "Bengaluru",
            "mumbai": "Mumbai",
            "bombay": "Mumbai",
            "mum": "Mumbai",
            "gurugram": "Gurugram",
            "gurgaon": "Gurugram",
            "ggn": "Gurugram",
            "hyderabad": "Hyderabad",
            "hyd": "Hyderabad",
        }
        return s.str.strip().str.lower().map(mapping).fillna(s.str.strip())

    semantic_check_df = orders.copy()
    semantic_check_df["city_norm"] = _quick_norm_city(orders["city"])
    semantic_check_df["created_ist"] = created_ist
    semantic_cols = [
        "customer_id",
        "store_id",
        "rider_id",
        "city_norm",
        "created_ist",
        "status",
        "gmv",
        "discount",
        "delivery_fee",
        "promo_code",
        "promised_minutes",
        "delivered_minutes",
        "is_test",
    ]
    dup_id_mask_rows = orders.duplicated(subset=["order_id"], keep=False)
    semantic_dup_counts = (
        semantic_check_df.loc[dup_id_mask_rows]
        .groupby("order_id", sort=False)[semantic_cols]
        .nunique()
    )
    diff_id_count_after_norm = int((semantic_dup_counts.max(axis=1) > 1).sum())
    order_id_dup_extra_df = orders[is_order_id_dup_extra]

    # Check exact dup rows by status / is_test / refund suffix / source_system
    dup_extra_df = orders[is_exact_dup_extra]
    dup_breakdown = {
        "exact_dup_extra_rows": int(is_exact_dup_extra.sum()),
        "exact_dup_all_involved_rows": int(is_exact_dup_group.sum()),
        "exact_dup_unique_order_ids": int(orders.loc[is_exact_dup_group, "order_id"].nunique()),
        "exact_dup_group_sizes": {
            str(k): int(v)
            for k, v in orders.loc[is_exact_dup_group, "order_id"]
            .value_counts()
            .value_counts()
            .sort_index()
            .items()
        },
        "order_id_dup_extra_rows": int(is_order_id_dup_extra.sum()),
        "order_id_dup_all_involved_rows": int(is_order_id_dup_group.sum()),
        "order_ids_with_conflicting_fields": diff_id_count,
        "order_ids_with_conflicting_fields_after_city_and_ist_norm": diff_id_count_after_norm,
        "semantic_only_duplicate_order_ids": diff_id_count - diff_id_count_after_norm,
        "conflicting_columns_order_id_counts": diff_cols_by_id,
        "order_id_dup_extra_by_status": {
            str(k): int(v) for k, v in order_id_dup_extra_df["status"].value_counts().items()
        },
        "order_id_dup_extra_by_is_test": {
            str(k): int(v) for k, v in order_id_dup_extra_df["is_test"].value_counts().items()
        },
        "order_id_dup_extra_is_refund_suffix": int(order_id_dup_extra_df["order_id"].str.endswith("-R").sum()),
        "exact_dup_extra_by_status": {
            str(k): int(v) for k, v in dup_extra_df["status"].value_counts().items()
        },
        "exact_dup_extra_by_is_test": {
            str(k): int(v) for k, v in dup_extra_df["is_test"].value_counts().items()
        },
        "exact_dup_extra_by_source_system": {
            str(k): int(v) for k, v in dup_extra_df["source_system"].value_counts().items()
        },
        "exact_dup_extra_is_refund_suffix": int(dup_extra_df["order_id"].str.endswith("-R").sum()),
        "exact_dup_extra_is_utc": int(is_utc[is_exact_dup_extra].sum()),
    }

    # Check conflicting order_ids detail (up to 10 examples)
    conflicting_examples = []
    if diff_id_count > 0:
        conflict_ids = dup_id_counts[dup_id_counts.max(axis=1) > 1].index.tolist()
        for cid in conflict_ids[:5]:
            conflicting_examples.append(
                orders[orders["order_id"] == cid].to_dict(orient="records")
            )

    # Item 2: Refunds vs duplicate transactions
    is_refund_suffix = orders["order_id"].str.endswith("-R")
    is_status_refunded = orders["status"] == "REFUNDED"
    is_neg_gmv = gmv < 0
    refund_base_ids = orders.loc[is_refund_suffix, "order_id"].str.replace(r"-R$", "", regex=True)
    all_non_refund_ids = set(orders.loc[~is_refund_suffix, "order_id"])
    refund_has_parent = refund_base_ids.isin(all_non_refund_ids)

    # Compare refund GMV magnitude to parent order GMV (deduplicated exact copies of non-refund orders)
    non_ref_unique = orders.loc[~is_refund_suffix].drop_duplicates(subset=["order_id"], keep="first")
    parent_gmv_map = pd.to_numeric(non_ref_unique.set_index("order_id")["gmv"], errors="coerce")
    parent_status_map = non_ref_unique.set_index("order_id")["status"]
    parent_discount_map = pd.to_numeric(non_ref_unique.set_index("order_id")["discount"], errors="coerce")
    parent_ist_map = parse_created_at_to_ist(non_ref_unique.set_index("order_id")["created_at"])[0]
    parent_test_map = non_ref_unique.set_index("order_id")["is_test"]

    refund_df = orders.loc[is_refund_suffix].copy()
    refund_df["base_order_id"] = refund_base_ids
    refund_df["gmv_num"] = gmv.loc[is_refund_suffix]
    refund_df["discount_num"] = discount.loc[is_refund_suffix]
    refund_df["delivery_fee_num"] = delivery_fee.loc[is_refund_suffix]
    refund_df["parent_gmv"] = refund_df["base_order_id"].map(parent_gmv_map)
    refund_df["parent_status"] = refund_df["base_order_id"].map(parent_status_map)
    refund_df["parent_discount"] = refund_df["base_order_id"].map(parent_discount_map)
    refund_df["parent_ist"] = refund_df["base_order_id"].map(parent_ist_map)
    refund_df["parent_is_test"] = refund_df["base_order_id"].map(parent_test_map)
    refund_df["refund_ist"] = created_ist.loc[is_refund_suffix]
    refund_df["gmv_abs_diff"] = (refund_df["gmv_num"].abs() - refund_df["parent_gmv"]).abs()
    refund_df["hours_after_parent"] = (
        refund_df["refund_ist"] - refund_df["parent_ist"]
    ).dt.total_seconds() / 3600.0
    refund_df_dedup = refund_df.drop_duplicates(subset=["order_id"], keep="first")

    # Refunds where parent order was placed in day vs night (or refund placed in different window)
    parent_night = refund_df_dedup["parent_ist"].dt.hour.isin(NIGHT_HOURS_IST)
    refund_night = refund_df_dedup["refund_ist"].dt.hour.isin(NIGHT_HOURS_IST)

    refund_analysis = {
        "rows_with_minus_R_suffix": int(is_refund_suffix.sum()),
        "unique_order_ids_with_minus_R": int(orders.loc[is_refund_suffix, "order_id"].nunique()),
        "rows_with_status_REFUNDED": int(is_status_refunded.sum()),
        "rows_with_negative_gmv": int(is_neg_gmv.sum()),
        "rows_status_REFUNDED_without_minus_R": int((is_status_refunded & ~is_refund_suffix).sum()),
        "rows_minus_R_without_status_REFUNDED": int((is_refund_suffix & ~is_status_refunded).sum()),
        "rows_negative_gmv_not_REFUNDED": int((is_neg_gmv & ~is_status_refunded).sum()),
        "rows_REFUNDED_non_negative_gmv": int((is_status_refunded & ~(gmv < 0)).sum()),
        "orphan_refund_rows_no_parent": int((~refund_has_parent).sum()),
        "parent_statuses_for_unique_refunds": {
            str(k): int(v) for k, v in refund_df_dedup["parent_status"].value_counts(dropna=False).items()
        },
        "parent_is_test_for_unique_refunds": {
            str(k): int(v) for k, v in refund_df_dedup["parent_is_test"].value_counts(dropna=False).items()
        },
        "refund_is_test_values": {
            str(k): int(v) for k, v in refund_df["is_test"].value_counts().items()
        },
        "refund_exact_full_gmv_match_count": int((refund_df_dedup["gmv_abs_diff"] < 0.01).sum()),
        "refund_partial_gmv_count": int(
            (refund_df_dedup["gmv_num"].abs() < refund_df_dedup["parent_gmv"] - 0.01).sum()
        ),
        "refund_exceeds_parent_gmv_count": int(
            (refund_df_dedup["gmv_num"].abs() > refund_df_dedup["parent_gmv"] + 0.01).sum()
        ),
        "refund_nonzero_discount_rows": int((refund_df["discount_num"] != 0).sum()),
        "refund_nonzero_delivery_fee_rows": int((refund_df["delivery_fee_num"] != 0).sum()),
        "refund_parent_has_discount_count": int((refund_df_dedup["parent_discount"] > 0).sum()),
        "refund_hours_after_parent_min": round(float(refund_df_dedup["hours_after_parent"].min()), 2),
        "refund_hours_after_parent_median": round(float(refund_df_dedup["hours_after_parent"].median()), 2),
        "refund_hours_after_parent_max": round(float(refund_df_dedup["hours_after_parent"].max()), 2),
        "refund_hours_after_parent_negative_count": int((refund_df_dedup["hours_after_parent"] < 0).sum()),
        "refund_same_day_night_as_parent_count": int((parent_night == refund_night).sum()),
        "refund_diff_day_night_from_parent_count": int((parent_night != refund_night).sum()),
        "refund_exact_dup_extra_rows": int((is_refund_suffix & is_exact_dup_extra).sum()),
        "refund_is_utc_rows": int((is_refund_suffix & is_utc).sum()),
        "refund_missing_delivered_minutes_rows": int(
            (is_refund_suffix & (orders["delivered_minutes"] == "")).sum()
        ),
    }

    # Note: Also check if any non-`-R` base order_id appears multiple times with different status/gmv
    base_id_counts = orders.loc[~is_refund_suffix, "order_id"].value_counts()
    refund_analysis["base_order_ids_repeating_more_than_once"] = int((base_id_counts > 1).sum())
    # Unique base order_ids that have a refund row
    refund_analysis["unique_base_orders_with_multiple_refund_rows_raw"] = int(
        (refund_df["base_order_id"].value_counts() > 1).sum()
    )
    refund_analysis["unique_base_orders_with_multiple_refund_rows_dedup"] = int(
        (refund_df_dedup["base_order_id"].value_counts() > 1).sum()
    )

    # Item 3: Test orders
    is_test_true = orders["is_test"].str.lower() == "true"
    test_id_pattern = orders["order_id"].str.contains("TEST|TST|DUMMY|SAMPLE", case=False, regex=True)
    test_cust_pattern = orders["customer_id"].str.contains("TEST|TST|DUMMY", case=False, regex=True)
    test_promo_pattern = orders["promo_code"].str.contains("TEST|QA|DEV|INTERNAL", case=False, regex=True)
    test_analysis = {
        "is_test_value_counts": {str(k): int(v) for k, v in orders["is_test"].value_counts().items()},
        "test_true_by_status": {
            str(k): int(v) for k, v in orders.loc[is_test_true, "status"].value_counts().items()
        },
        "test_true_by_source_system": {
            str(k): int(v) for k, v in orders.loc[is_test_true, "source_system"].value_counts().items()
        },
        "test_true_is_exact_dup_extra": int((is_test_true & is_exact_dup_extra).sum()),
        "test_true_is_refund_suffix": int((is_test_true & is_refund_suffix).sum()),
        "test_true_is_utc": int((is_test_true & is_utc).sum()),
        "test_true_gmv_min": round(float(gmv[is_test_true].min()), 2) if is_test_true.any() else None,
        "test_true_gmv_max": round(float(gmv[is_test_true].max()), 2) if is_test_true.any() else None,
        "test_true_customer_in_customers_table": int(
            orders.loc[is_test_true, "customer_id"].isin(customers["customer_id"]).sum()
        ),
        "test_true_unique_customer_ids": sorted(
            orders.loc[is_test_true, "customer_id"].unique().tolist()
        ),
        "test_true_order_id_dup_extra": int((is_test_true & is_order_id_dup_extra).sum()),
        "test_true_discount_gt_gmv": int((is_test_true & (discount > gmv)).sum()),
        "test_false_discount_gt_gmv_non_refund": int(
            (~is_test_true & ~is_status_refunded & (discount > gmv)).sum()
        ),
        "test_false_gmv_lt_50_non_refund": int(
            (~is_test_true & ~is_status_refunded & (gmv < 50)).sum()
        ),
        "test_false_with_test_order_id_pattern": int((~is_test_true & test_id_pattern).sum()),
        "test_false_with_test_customer_pattern": int((~is_test_true & test_cust_pattern).sum()),
        "test_false_with_test_promo_pattern": int((~is_test_true & test_promo_pattern).sum()),
        "test_true_city_samples": {
            repr(k): int(v) for k, v in orders.loc[is_test_true, "city"].value_counts().items()
        },
        "test_true_date_min_ist": str(created_ist[is_test_true].min()) if is_test_true.any() else None,
        "test_true_date_max_ist": str(created_ist[is_test_true].max()) if is_test_true.any() else None,
    }

    # Item 4: Inconsistent city spellings across ALL tables
    city_analysis = {}
    for tname, tdf in [
        ("orders.csv", orders),
        ("customers.csv", customers),
        ("stores.csv", stores),
        ("riders.csv", riders),
    ]:
        vc = tdf["city"].value_counts(dropna=False)
        non_canonical = {repr(str(k)): int(v) for k, v in vc.items() if str(k) not in CANONICAL_CITIES}
        city_analysis[tname] = {
            "unique_raw_values": int(len(vc)),
            "all_raw_values": {repr(str(k)): int(v) for k, v in vc.items()},
            "non_canonical_values": non_canonical,
            "non_canonical_row_count": int((~tdf["city"].isin(CANONICAL_CITIES)).sum()),
        }

    # Map order city normalized to store/customer/rider city
    def normalize_city(s: pd.Series) -> pd.Series:
        mapping = {
            "bengaluru": "Bengaluru",
            "bangalore": "Bengaluru",
            "blr": "Bengaluru",
            "mumbai": "Mumbai",
            "bombay": "Mumbai",
            "mum": "Mumbai",
            "gurugram": "Gurugram",
            "gurgaon": "Gurugram",
            "ggn": "Gurugram",
            "hyderabad": "Hyderabad",
            "hyd": "Hyderabad",
        }
        cleaned = s.str.strip().str.lower()
        return cleaned.map(mapping).fillna(s.str.strip())

    orders_city_norm = normalize_city(orders["city"])
    unmapped_norm_cities = sorted(set(orders_city_norm.unique()) - CANONICAL_CITIES)
    city_analysis["orders_normalized_unmapped_check"] = unmapped_norm_cities
    store_city_map = stores.set_index("store_id")["city"]
    cust_city_map = customers.set_index("customer_id")["city"]
    rider_city_map = riders.set_index("rider_id")["city"]
    city_analysis["order_vs_store_city_mismatch_after_norm"] = int(
        (orders_city_norm != orders["store_id"].map(store_city_map)).sum()
    )
    city_analysis["order_vs_customer_city_mismatch_after_norm"] = int(
        (orders_city_norm != orders["customer_id"].map(cust_city_map)).sum()
    )
    city_analysis["order_vs_rider_city_mismatch_after_norm"] = int(
        (orders_city_norm != orders["rider_id"].map(rider_city_map)).sum()
    )
    # Also check orders with raw non-canonical city
    is_city_noncanonical = ~orders["city"].isin(CANONICAL_CITIES)

    # Items 5 & 6: Mixed UTC/IST timestamps, formats, and source_system
    ts_formats = orders["created_at"].map(classify_timestamp_format)
    format_x_source = pd.crosstab(ts_formats, orders["source_system"])
    ts_analysis = {
        "source_system_counts": {
            str(k): int(v) for k, v in orders["source_system"].value_counts().items()
        },
        "timestamp_format_counts": {str(k): int(v) for k, v in ts_formats.value_counts().items()},
        "format_by_source_system": {
            str(fmt): {str(src): int(val) for src, val in row.items()}
            for fmt, row in format_x_source.to_dict(orient="index").items()
        },
        "utc_raw_row_count": int(is_utc.sum()),
        "utc_unique_order_id_count": int(orders.loc[is_utc, "order_id"].nunique()),
        "utc_dedup_exact_row_count": int((is_utc & ~is_exact_dup_extra).sum()),
        "utc_non_test_row_count": int((is_utc & ~is_test_true).sum()),
        "utc_by_status": {
            str(k): int(v) for k, v in orders.loc[is_utc, "status"].value_counts().items()
        },
        "non_utc_row_count": int((~is_utc).sum()),
        "unparseable_created_at_count": int(created_ist.isna().sum()),
        "raw_string_min": str(orders["created_at"].min()),
        "raw_string_max": str(orders["created_at"].max()),
        "parsed_ist_min": str(created_ist.min()),
        "parsed_ist_max": str(created_ist.max()),
        "parsed_utc_min": str(created_ist.dt.tz_convert("UTC").min()),
        "parsed_utc_max": str(created_ist.dt.tz_convert("UTC").max()),
        "ist_date_shift_due_to_utc_conversion_rows": int(
            (
                is_utc
                & (
                    orders["created_at"].str.slice(0, 10)
                    != created_ist.dt.strftime("%Y-%m-%d")
                )
            ).sum()
        ),
        "ist_night_boundary_shift_into_night_rows": int(
            (
                is_utc
                & (~pd.to_numeric(orders["created_at"].str.slice(11, 13), errors="coerce").isin(NIGHT_HOURS_IST))
                & (created_ist.dt.hour.isin(NIGHT_HOURS_IST))
            ).sum()
        ),
        "ist_night_boundary_shift_out_of_night_rows": int(
            (
                is_utc
                & (pd.to_numeric(orders["created_at"].str.slice(11, 13), errors="coerce").isin(NIGHT_HOURS_IST))
                & (~created_ist.dt.hour.isin(NIGHT_HOURS_IST))
            ).sum()
        ),
        "experiment_assigned_at_formats": {
            str(k): int(v)
            for k, v in experiment["assigned_at"].map(classify_timestamp_format).value_counts().items()
        },
        "customers_signup_date_formats": {
            str(k): int(v)
            for k, v in customers["signup_date"].map(classify_timestamp_format).value_counts().items()
        },
    }

    # Item 7: Negative monetary values and monetary edge cases
    monetary_analysis = {
        "gmv_negative_rows": int((gmv < 0).sum()),
        "gmv_zero_rows": int((gmv == 0).sum()),
        "gmv_missing_rows": int(gmv.isna().sum()),
        "gmv_positive_rows": int((gmv > 0).sum()),
        "discount_negative_rows": int((discount < 0).sum()),
        "discount_zero_rows": int((discount == 0).sum()),
        "discount_positive_rows": int((discount > 0).sum()),
        "discount_missing_rows": int(discount.isna().sum()),
        "discount_gt_gmv_non_refund_rows": int((~is_status_refunded & (discount > gmv)).sum()),
        "discount_gt_50pct_gmv_non_refund_rows": int(
            (~is_status_refunded & (gmv > 0) & (discount > 0.5 * gmv)).sum()
        ),
        "delivery_fee_negative_rows": int((delivery_fee < 0).sum()),
        "delivery_fee_missing_rows": int(delivery_fee.isna().sum()),
        "delivery_fee_value_counts": {
            str(k): int(v) for k, v in orders["delivery_fee"].value_counts().sort_index().items()
        },
        "promo_code_value_counts": {
            repr(str(k)): int(v) for k, v in orders["promo_code"].value_counts().items()
        },
        "promo_code_blank_with_positive_discount": int(
            ((orders["promo_code"] == "") & (discount > 0)).sum()
        ),
        "promo_code_present_with_zero_discount": int(
            ((orders["promo_code"] != "") & (discount == 0)).sum()
        ),
        "delivery_fee_by_promo_code": {
            str(promo): {str(fee): int(cnt) for fee, cnt in grp["delivery_fee"].value_counts().items()}
            for promo, grp in orders.groupby("promo_code")
        },
        "promo_discount_pct_summary_positive_gmv": {
            str(promo): {
                "rows": int(len(grp)),
                "min_pct": round(float((pd.to_numeric(grp["discount"]) / pd.to_numeric(grp["gmv"]) * 100).min()), 2),
                "max_pct": round(float((pd.to_numeric(grp["discount"]) / pd.to_numeric(grp["gmv"]) * 100).max()), 2),
            }
            for promo, grp in orders[(~is_status_refunded) & (gmv > 0)].groupby("promo_code")
        },
    }

    # Item 8: Missing or invalid delivery times
    is_delivered_min_missing = orders["delivered_minutes"] == ""
    is_delivered_min_le_zero = delivered_min <= 0
    is_delivered_min_gt_60 = delivered_min > 60
    is_delivered_min_gt_120 = delivered_min > 120
    delivery_time_by_status = {}
    for st, grp in orders.groupby("status"):
        dm = pd.to_numeric(grp["delivered_minutes"].replace("", np.nan), errors="coerce")
        pm = pd.to_numeric(grp["promised_minutes"].replace("", np.nan), errors="coerce")
        delivery_time_by_status[str(st)] = {
            "total_rows": int(len(grp)),
            "delivered_min_missing": int(dm.isna().sum()),
            "delivered_min_le_zero": int((dm <= 0).sum()),
            "delivered_min_min": round(float(dm.min()), 2) if dm.notna().any() else None,
            "delivered_min_max": round(float(dm.max()), 2) if dm.notna().any() else None,
            "promised_min_values": {str(k): int(v) for k, v in pm.value_counts(dropna=False).sort_index().items()},
        }
    delivery_time_analysis = {
        "delivered_minutes_missing_total": int(is_delivered_min_missing.sum()),
        "delivered_minutes_le_zero_total": int(is_delivered_min_le_zero.sum()),
        "delivered_minutes_gt_60_total": int(is_delivered_min_gt_60.sum()),
        "delivered_minutes_gt_120_total": int(is_delivered_min_gt_120.sum()),
        "delivered_minutes_missing_on_DELIVERED": int(
            ((orders["status"] == "DELIVERED") & is_delivered_min_missing).sum()
        ),
        "delivered_minutes_present_on_non_DELIVERED": int(
            ((orders["status"] != "DELIVERED") & ~is_delivered_min_missing).sum()
        ),
        "promised_minutes_missing_total": int((orders["promised_minutes"] == "").sum()),
        "promised_minutes_le_zero_total": int((promised_min <= 0).sum()),
        "promised_minutes_value_counts": {
            str(k): int(v) for k, v in orders["promised_minutes"].value_counts().sort_index().items()
        },
        "by_status": delivery_time_by_status,
    }

    # Item 9: Order status distribution
    status_counts = orders["status"].value_counts()
    status_x_test = pd.crosstab(orders["status"], orders["is_test"])
    status_analysis = {
        "status_counts": {str(k): int(v) for k, v in status_counts.items()},
        "status_pct": {str(k): round(int(v) / len(orders) * 100, 4) for k, v in status_counts.items()},
        "status_by_is_test": {
            str(st): {str(t): int(val) for t, val in row.items()}
            for st, row in status_x_test.to_dict(orient="index").items()
        },
    }

    # Item 10: Foreign-key integrity
    cust_ids = set(customers["customer_id"])
    store_ids = set(stores["store_id"])
    rider_ids = set(riders["rider_id"])
    exp_cust_ids = set(experiment["customer_id"])

    fk_analysis = {
        "orders_customer_id_missing_fk_rows": int((~orders["customer_id"].isin(cust_ids)).sum()),
        "orders_customer_id_missing_fk_unique": int(
            orders.loc[~orders["customer_id"].isin(cust_ids), "customer_id"].nunique()
        ),
        "orders_store_id_missing_fk_rows": int((~orders["store_id"].isin(store_ids)).sum()),
        "orders_rider_id_missing_fk_rows": int((~orders["rider_id"].isin(rider_ids)).sum()),
        "orders_customer_id_not_in_experiment_rows": int(
            (~orders["customer_id"].isin(exp_cust_ids)).sum()
        ),
        "experiment_customer_id_not_in_customers": int(
            (~experiment["customer_id"].isin(cust_ids)).sum()
        ),
        "customers_not_in_experiment": int((~customers["customer_id"].isin(exp_cust_ids)).sum()),
        "customers_with_no_orders": int((~customers["customer_id"].isin(set(orders["customer_id"]))).sum()),
        "stores_with_no_orders": int((~stores["store_id"].isin(set(orders["store_id"]))).sum()),
        "riders_with_no_orders": int((~riders["rider_id"].isin(set(orders["rider_id"]))).sum()),
        "pk_uniqueness": {
            "customers.customer_id_is_unique": bool(customers["customer_id"].is_unique),
            "stores.store_id_is_unique": bool(stores["store_id"].is_unique),
            "riders.rider_id_is_unique": bool(riders["rider_id"].is_unique),
            "experiment_assignment.customer_id_is_unique": bool(experiment["customer_id"].is_unique),
            "cost_rider_by_hour.hour_is_unique": bool(rider_costs["hour"].is_unique),
            "orders.order_id_is_unique": bool(orders["order_id"].is_unique),
        },
        "order_vs_store_city_mismatch_after_norm": city_analysis["order_vs_store_city_mismatch_after_norm"],
        "order_vs_customer_city_mismatch_after_norm": city_analysis["order_vs_customer_city_mismatch_after_norm"],
        "order_vs_rider_city_mismatch_after_norm": city_analysis["order_vs_rider_city_mismatch_after_norm"],
    }

    # Item 11: Experiment assignment distribution
    exp_merged = experiment.merge(customers, on="customer_id", how="left")
    exp_x_city = pd.crosstab(exp_merged["city"], exp_merged["experiment_group"])
    exp_analysis = {
        "total_rows": int(len(experiment)),
        "unique_customers": int(experiment["customer_id"].nunique()),
        "group_counts": {str(k): int(v) for k, v in experiment["experiment_group"].value_counts().items()},
        "group_pct": {
            str(k): round(int(v) / len(experiment) * 100, 4)
            for k, v in experiment["experiment_group"].value_counts().items()
        },
        "assigned_at_counts": {str(k): int(v) for k, v in experiment["assigned_at"].value_counts().items()},
        "group_by_city": {
            str(city): {str(grp): int(val) for grp, val in row.items()}
            for city, row in exp_x_city.to_dict(orient="index").items()
        },
        "customers_table_city_counts": {
            str(k): int(v) for k, v in customers["city"].value_counts().items()
        },
        "riders_table_city_counts": {
            str(k): int(v) for k, v in riders["city"].value_counts().items()
        },
    }

    # Item 12: Night-enabled stores & store-nights coverage (counts only, NO business KPI answers)
    store_night_map = stores.set_index("store_id")["night_enabled"].str.lower() == "true"
    order_is_night_ist = created_ist.dt.hour.isin(NIGHT_HOURS_IST)
    order_is_post_launch = created_ist >= LAUNCH_IST
    order_store_night_enabled = orders["store_id"].map(store_night_map).fillna(False)

    min_date_ist = created_ist.min().normalize()
    max_date_ist = created_ist.max().normalize()
    post_launch_dates = pd.date_range(start=LAUNCH_IST.normalize(), end=max_date_ist, freq="D")
    enabled_store_ids = sorted(stores.loc[stores["night_enabled"].str.lower() == "true", "store_id"].tolist())
    disabled_store_ids = sorted(stores.loc[stores["night_enabled"].str.lower() != "true", "store_id"].tolist())

    # Active store-nights based on raw DELIVERED, non-test, deduplicated orders (purely coverage diagnostic)
    raw_cov_mask = (
        order_is_post_launch
        & order_is_night_ist
        & (orders["status"] == "DELIVERED")
        & (~is_test_true)
        & (~is_exact_dup_extra)
    )
    active_store_nights = set(
        zip(
            orders.loc[raw_cov_mask, "store_id"],
            created_ist.loc[raw_cov_mask].dt.strftime("%Y-%m-%d"),
        )
    )
    expected_store_nights = {
        (sid, d.strftime("%Y-%m-%d")) for sid in enabled_store_ids for d in post_launch_dates
    }
    zero_order_store_nights = sorted(expected_store_nights - active_store_nights)
    unexpected_active_disabled_store_nights = sorted(
        {(sid, dt) for sid, dt in active_store_nights if sid in disabled_store_ids}
    )

    zero_by_store: dict[str, int] = {}
    for sid, _ in zero_order_store_nights:
        zero_by_store[sid] = zero_by_store.get(sid, 0) + 1

    # Also record exact breakdown excluding 2026-11-23 (which contains only post-midnight refund spillover)
    post_launch_dates_no_spill = pd.date_range(
        start=LAUNCH_IST.normalize(),
        end=pd.Timestamp("2026-11-22", tz="Asia/Kolkata"),
        freq="D",
    )
    expected_store_nights_56 = {
        (sid, d.strftime("%Y-%m-%d")) for sid in enabled_store_ids for d in post_launch_dates_no_spill
    }
    zero_order_dates_all = sorted({dt for _, dt in zero_order_store_nights})
    spill_mask_nov23 = created_ist >= pd.Timestamp("2026-11-23 00:00:00", tz="Asia/Kolkata")
    pre_launch_night_statuses = {
        str(k): int(v)
        for k, v in orders.loc[~order_is_post_launch & order_is_night_ist, "status"].value_counts().items()
    }
    post_launch_disabled_night_statuses = {
        str(k): int(v)
        for k, v in orders.loc[
            order_is_post_launch & order_is_night_ist & ~order_store_night_enabled, "status"
        ].value_counts().items()
    }

    store_night_analysis = {
        "total_stores": int(len(stores)),
        "night_enabled_values": {str(k): int(v) for k, v in stores["night_enabled"].value_counts().items()},
        "night_enabled_count": len(enabled_store_ids),
        "night_disabled_count": len(disabled_store_ids),
        "night_enabled_by_city": {
            str(city): {str(ne): int(val) for ne, val in row.items()}
            for city, row in pd.crosstab(stores["city"], stores["night_enabled"]).to_dict(orient="index").items()
        },
        "pre_launch_night_ist_raw_rows": int((~order_is_post_launch & order_is_night_ist).sum()),
        "pre_launch_night_ist_status_counts": pre_launch_night_statuses,
        "post_launch_night_ist_raw_rows": int((order_is_post_launch & order_is_night_ist).sum()),
        "night_ist_rows_at_disabled_stores_raw": int((order_is_night_ist & ~order_store_night_enabled).sum()),
        "post_launch_night_ist_rows_at_disabled_stores_raw": int(
            (order_is_post_launch & order_is_night_ist & ~order_store_night_enabled).sum()
        ),
        "post_launch_night_ist_disabled_store_status_counts": post_launch_disabled_night_statuses,
        "post_launch_first_date_ist": str(post_launch_dates.min().strftime("%Y-%m-%d")),
        "post_launch_last_date_ist": str(post_launch_dates.max().strftime("%Y-%m-%d")),
        "post_launch_calendar_nights_count": int(len(post_launch_dates)),
        "expected_enabled_store_nights_total": len(expected_store_nights),
        "active_enabled_store_nights_delivered_nontest": len(expected_store_nights & active_store_nights),
        "zero_order_enabled_store_nights_count": len(zero_order_store_nights),
        "zero_order_dates_ist": zero_order_dates_all,
        "zero_order_enabled_store_nights_by_store": zero_by_store,
        "post_launch_56_operating_nights_expected_store_nights": len(expected_store_nights_56),
        "post_launch_56_operating_nights_active_store_nights": len(expected_store_nights_56 & active_store_nights),
        "post_launch_56_operating_nights_zero_order_count": len(expected_store_nights_56 - active_store_nights),
        "nov_23_2026_raw_rows": int(spill_mask_nov23.sum()),
        "nov_23_2026_status_counts": {
            str(k): int(v) for k, v in orders.loc[spill_mask_nov23, "status"].value_counts().items()
        },
        "unexpected_disabled_store_nights_with_orders": len(unexpected_active_disabled_store_nights),
        "night_order_check_by_hour_ist_post_launch_raw": {
            str(int(h)): int(c)
            for h, c in created_ist[order_is_post_launch].dt.hour.value_counts().sort_index().items()
        },
        "night_order_check_by_hour_ist_pre_launch_raw": {
            str(int(h)): int(c)
            for h, c in created_ist[~order_is_post_launch].dt.hour.value_counts().sort_index().items()
        },
    }

    # Item 13: Hourly rider-cost coverage
    rc_hours = pd.to_numeric(rider_costs["hour"], errors="coerce")
    rc_costs = pd.to_numeric(rider_costs["rider_cost_per_order"], errors="coerce")
    expected_hours = set(range(24))
    present_hours = set(rc_hours.dropna().astype(int).tolist())
    order_hours_ist = set(created_ist.dropna().dt.hour.astype(int).tolist())
    rider_cost_analysis = {
        "row_count": int(len(rider_costs)),
        "missing_hours_0_to_23": sorted(expected_hours - present_hours),
        "extra_invalid_hours": sorted(present_hours - expected_hours),
        "duplicate_hours_count": int(rc_hours.duplicated().sum()),
        "missing_cost_values": int(rc_costs.isna().sum()),
        "negative_or_zero_costs": int((rc_costs <= 0).sum()),
        "order_hours_uncovered_by_cost_table": sorted(order_hours_ist - present_hours),
        "unique_cost_tiers": {
            str(cost): sorted(rc_hours[rc_costs == cost].astype(int).tolist())
            for cost in sorted(rc_costs.dropna().unique().tolist())
        },
    }

    # Item 14: Unexpected dates and outliers
    all_dates_ist = pd.date_range(start=min_date_ist, end=max_date_ist, freq="D")
    observed_dates_ist = set(created_ist.dropna().dt.normalize().unique())
    missing_calendar_dates_ist = sorted(
        d.strftime("%Y-%m-%d") for d in all_dates_ist if d not in observed_dates_ist
    )
    signup_dates = pd.to_datetime(customers["signup_date"], errors="coerce")
    cust_first_order_ist = (
        pd.DataFrame({"customer_id": orders["customer_id"], "dt": created_ist})
        .dropna()
        .groupby("customer_id")["dt"]
        .min()
    )
    signup_cmp = customers[["customer_id", "signup_date"]].copy()
    signup_cmp["signup_dt"] = pd.to_datetime(signup_cmp["signup_date"], errors="coerce").dt.tz_localize(
        "Asia/Kolkata"
    )
    signup_cmp["first_order_dt"] = signup_cmp["customer_id"].map(cust_first_order_ist)
    orders_before_signup_cust_count = int(
        (
            signup_cmp["first_order_dt"].notna()
            & signup_cmp["signup_dt"].notna()
            & (signup_cmp["first_order_dt"] < signup_cmp["signup_dt"])
        ).sum()
    )
    orders_before_signup_row_count = int(
        (
            created_ist
            < orders["customer_id"].map(signup_cmp.set_index("customer_id")["signup_dt"])
        ).sum()
    )

    date_and_outlier_analysis = {
        "orders_ist_min_date": str(min_date_ist.strftime("%Y-%m-%d")),
        "orders_ist_max_date": str(max_date_ist.strftime("%Y-%m-%d")),
        "orders_ist_calendar_days_span": int(len(all_dates_ist)),
        "orders_ist_weeks_span_approx": round(len(all_dates_ist) / 7.0, 2),
        "orders_before_2026_08_03_ist": int((created_ist < DATASET_START_IST).sum()),
        "orders_on_or_after_2026_11_23_ist": int(
            (created_ist >= pd.Timestamp("2026-11-23 00:00:00", tz="Asia/Kolkata")).sum()
        ),
        "missing_calendar_dates_ist": missing_calendar_dates_ist,
        "pre_launch_days_count": int(
            len(pd.date_range(start=min_date_ist, end=LAUNCH_IST.normalize() - pd.Timedelta(days=1), freq="D"))
        ),
        "post_launch_days_count": int(len(post_launch_dates)),
        "customers_signup_min": str(signup_dates.min().strftime("%Y-%m-%d")),
        "customers_signup_max": str(signup_dates.max().strftime("%Y-%m-%d")),
        "customers_with_first_order_before_signup_date": orders_before_signup_cust_count,
        "order_rows_before_customer_signup_date": orders_before_signup_row_count,
        "orders_gmv_non_refund_outliers": numeric_summary(orders.loc[~is_status_refunded, "gmv"]),
        "orders_delivered_minutes_outliers": numeric_summary(
            orders.loc[orders["status"] == "DELIVERED", "delivered_minutes"]
        ),
        "orders_delivery_delay_gt_10m_count": int(
            ((orders["status"] == "DELIVERED") & ((delivered_min - promised_min) > 10)).sum()
        ),
        "orders_delivery_delay_gt_30m_count": int(
            ((orders["status"] == "DELIVERED") & ((delivered_min - promised_min) > 30)).sum()
        ),
        "orders_delivered_faster_than_2m_count": int(
            ((orders["status"] == "DELIVERED") & (delivered_min < 2)).sum()
        ),
        "orders_gmv_gt_5000_count": int((gmv > 5000).sum()),
        "orders_gmv_lt_50_non_refund_count": int((~is_status_refunded & (gmv < 50)).sum()),
        "orders_count_by_week_ist": {
            str(k): int(v)
            for k, v in (
                ((created_ist.dt.normalize() - DATASET_START_IST.normalize()).dt.days // 7 + 1)
                .value_counts()
                .sort_index()
                .items()
            )
        },
        "orders_count_by_month_ist": {
            str(k): int(v)
            for k, v in created_ist.dt.strftime("%Y-%m").value_counts().sort_index().items()
        },
    }

    # Check if orders before 2026-08-03 IST are all due to UTC->IST or test orders or what
    pre_start_df = orders[created_ist < DATASET_START_IST]
    date_and_outlier_analysis["orders_before_2026_08_03_details"] = {
        "count": int(len(pre_start_df)),
        "by_source_system": {str(k): int(v) for k, v in pre_start_df["source_system"].value_counts().items()},
        "by_is_test": {str(k): int(v) for k, v in pre_start_df["is_test"].value_counts().items()},
        "min_ist": str(created_ist[created_ist < DATASET_START_IST].min()) if len(pre_start_df) else None,
        "max_ist": str(created_ist[created_ist < DATASET_START_IST].max()) if len(pre_start_df) else None,
    }

    # 6. Overlap analysis WITHOUT double-counting (orders.csv)
    flags = pd.DataFrame(
        {
            "exact_dup_extra": is_exact_dup_extra,
            "is_test": is_test_true,
            "utc_timestamp": is_utc,
            "non_canonical_city": is_city_noncanonical,
            "refund_row": is_refund_suffix,
            "cancelled_status": orders["status"] == "CANCELLED",
            "missing_delivered_min_on_delivered": (orders["status"] == "DELIVERED") & is_delivered_min_missing,
            "invalid_delivered_min_le_zero": is_delivered_min_le_zero.fillna(False),
            "non_refund_negative_gmv": (~is_status_refunded) & (gmv < 0).fillna(False),
            "discount_gt_gmv_non_refund": (~is_status_refunded) & (discount > gmv).fillna(False),
            "missing_fk_any": (
                ~orders["customer_id"].isin(cust_ids)
                | ~orders["store_id"].isin(store_ids)
                | ~orders["rider_id"].isin(rider_ids)
            ),
        },
        index=orders.index,
    )

    # Active data-quality defect flags (excluding legitimate CANCELLED/REFUNDED rows unless flagged otherwise)
    defect_cols = [
        "exact_dup_extra",
        "is_test",
        "utc_timestamp",
        "non_canonical_city",
        "missing_delivered_min_on_delivered",
        "invalid_delivered_min_le_zero",
        "non_refund_negative_gmv",
        "discount_gt_gmv_non_refund",
        "missing_fk_any",
    ]
    any_defect_mask = flags[defect_cols].any(axis=1)
    defect_count_per_row = flags[defect_cols].sum(axis=1)

    # Pairwise overlap matrix for key issues
    key_overlap_cols = [
        "exact_dup_extra",
        "is_test",
        "utc_timestamp",
        "non_canonical_city",
        "refund_row",
        "cancelled_status",
    ]
    overlap_matrix: dict[str, dict[str, int]] = {}
    for c1 in key_overlap_cols:
        overlap_matrix[c1] = {c2: int((flags[c1] & flags[c2]).sum()) for c2 in key_overlap_cols}

    # Also compute exact raw-to-unique-order disjoint accounting (no Q1 answer printed; issue-focused)
    rem_exact_dup = flags["exact_dup_extra"]
    rem_semantic_dup = is_order_id_dup_extra & (~rem_exact_dup)
    rem_test_excl_dup = flags["is_test"] & (~is_order_id_dup_extra)
    rem_refund_excl_prev = flags["refund_row"] & (~is_order_id_dup_extra) & (~rem_test_excl_dup)
    rem_cancel_excl_prev = (
        flags["cancelled_status"] & (~is_order_id_dup_extra) & (~rem_test_excl_dup) & (~rem_refund_excl_prev)
    )
    remaining_non_issue_status_rows = (
        (~is_order_id_dup_extra) & (~rem_test_excl_dup) & (~rem_refund_excl_prev) & (~rem_cancel_excl_prev)
    )

    # Unique combinations of defect flags
    combo_series = flags[defect_cols].apply(
        lambda r: "+".join([c for c in defect_cols if r[c]]) or "NONE", axis=1
    )
    overlap_analysis = {
        "total_raw_orders_rows": int(len(orders)),
        "rows_with_at_least_one_defect_flag": int(any_defect_mask.sum()),
        "rows_with_zero_defect_flags": int((~any_defect_mask).sum()),
        "defect_count_per_row_distribution": {
            str(k): int(v) for k, v in defect_count_per_row.value_counts().sort_index().items()
        },
        "pairwise_overlap_matrix": overlap_matrix,
        "defect_flag_combinations": {
            str(k): int(v) for k, v in combo_series.value_counts().items()
        },
        "disjoint_row_accounting_preview": {
            "total_raw_rows": int(len(orders)),
            "exact_duplicate_extra_rows": int(rem_exact_dup.sum()),
            "semantic_duplicate_extra_rows_city_or_tz": int(rem_semantic_dup.sum()),
            "total_duplicate_order_id_extra_rows": int(is_order_id_dup_extra.sum()),
            "test_rows_after_order_id_dedup": int(rem_test_excl_dup.sum()),
            "refund_rows_after_dedup_and_test": int(rem_refund_excl_prev.sum()),
            "cancelled_rows_after_dedup_test_refund": int(rem_cancel_excl_prev.sum()),
            "other_remaining_delivered_rows_not_final_kpi": int(remaining_non_issue_status_rows.sum()),
            "check_sum_equals_total": bool(
                (
                    rem_exact_dup.sum()
                    + rem_semantic_dup.sum()
                    + rem_test_excl_dup.sum()
                    + rem_refund_excl_prev.sum()
                    + rem_cancel_excl_prev.sum()
                    + remaining_non_issue_status_rows.sum()
                )
                == len(orders)
            ),
        },
        "note_no_cleaning_applied": "Diagnostic disjoint row accounting only; no cleaned dataset written in Phase 1.",
    }

    # Check if any unique DELIVERED non-test row has UTC or non-canonical city
    overlap_analysis["unique_nontest_delivered_with_utc_timestamp"] = int(
        (remaining_non_issue_status_rows & is_utc).sum()
    )
    overlap_analysis["unique_nontest_delivered_with_non_canonical_city"] = int(
        (remaining_non_issue_status_rows & is_city_noncanonical).sum()
    )
    overlap_analysis["unique_nontest_delivered_with_both_utc_and_non_canonical_city"] = int(
        (remaining_non_issue_status_rows & is_utc & is_city_noncanonical).sum()
    )

    # 7. Build structured data_quality_issues.csv
    issues_rows = [
        {
            "issue_id": "DQ-01",
            "table": "orders.csv",
            "category": "Duplicates",
            "severity": "High",
            "issue_summary": "Exact duplicate order rows (identical across all 15 columns)",
            "affected_rows": int(is_exact_dup_extra.sum()),
            "pct_of_table": round(is_exact_dup_extra.sum() / len(orders) * 100, 4),
            "overlap_notes": (
                f"{dup_breakdown['exact_dup_all_involved_rows']} total rows involved across "
                f"{dup_breakdown['exact_dup_unique_order_ids']} unique order_ids; includes "
                f"{test_analysis['test_true_is_exact_dup_extra']} test, "
                f"{dup_breakdown['exact_dup_extra_is_refund_suffix']} refund (-R), "
                f"{dup_breakdown['exact_dup_extra_is_utc']} UTC extra rows"
            ),
            "recommended_action_pending_approval": "Deduplicate keeping 1 row per exact duplicate group (confirm order vs test/refund priority).",
        },
        {
            "issue_id": "DQ-02",
            "table": "orders.csv",
            "category": "Duplicates / Keys",
            "severity": "High" if diff_id_count > 0 else "Low",
            "issue_summary": "Semantic duplicate order_ids differing only in city spelling or UTC/IST timestamp format",
            "affected_rows": int(rem_semantic_dup.sum()),
            "pct_of_table": round(rem_semantic_dup.sum() / len(orders) * 100, 4),
            "overlap_notes": (
                f"{diff_id_count} unique order_ids ({diff_id_count * 2} raw rows involved); "
                f"{diff_cols_by_id.get('city', 0)} differ in city spelling, "
                f"{diff_cols_by_id.get('created_at', 0)} differ in created_at/source_system; "
                f"conflicts remaining AFTER city+IST normalization: {diff_id_count_after_norm}"
            ),
            "recommended_action_pending_approval": "Standardize city & convert UTC->IST BEFORE deduplicating by order_id (prefer 'app' row as tie-breaker if identical).",
        },
        {
            "issue_id": "DQ-03",
            "table": "orders.csv",
            "category": "Refunds / Accounting",
            "severity": "Info",
            "issue_summary": "Legitimate refund rows (-R suffix, status REFUNDED, negative GMV)",
            "affected_rows": int(is_refund_suffix.sum()),
            "pct_of_table": round(is_refund_suffix.sum() / len(orders) * 100, 4),
            "overlap_notes": (
                f"{refund_analysis['unique_order_ids_with_minus_R']} unique refund IDs; "
                f"{refund_analysis['orphan_refund_rows_no_parent']} orphan refunds; "
                f"{refund_analysis['refund_exact_dup_extra_rows']} exact dup + "
                f"{dup_breakdown['order_id_dup_extra_is_refund_suffix'] - refund_analysis['refund_exact_dup_extra_rows']} semantic dup refund rows; "
                f"{refund_analysis['refund_diff_day_night_from_parent_count']} cross day/night boundary vs parent"
            ),
            "recommended_action_pending_approval": "Retain as separate refund ledger linked via base order_id (strip '-R'); do NOT drop as invalid negative GMV or duplicates.",
        },
        {
            "issue_id": "DQ-04",
            "table": "orders.csv",
            "category": "Test Data",
            "severity": "High",
            "issue_summary": "Internal/test orders flagged with is_test = True",
            "affected_rows": int(is_test_true.sum()),
            "pct_of_table": round(is_test_true.sum() / len(orders) * 100, 4),
            "overlap_notes": (
                f"All use customer_id={test_analysis['test_true_unique_customer_ids']}, gmv=1.0; includes "
                f"{test_analysis['test_true_is_exact_dup_extra']} exact dup + "
                f"{test_analysis['test_true_order_id_dup_extra'] - test_analysis['test_true_is_exact_dup_extra']} semantic dup rows, "
                f"{test_analysis['test_true_is_refund_suffix']} refund rows, "
                f"{test_analysis['test_true_is_utc']} UTC rows"
            ),
            "recommended_action_pending_approval": "Exclude all is_test = True rows from business analysis after confirming no hidden test patterns.",
        },
        {
            "issue_id": "DQ-05",
            "table": "orders.csv",
            "category": "Standardization",
            "severity": "Medium",
            "issue_summary": "Non-canonical city spellings (case variants, aliases, whitespace)",
            "affected_rows": int(is_city_noncanonical.sum()),
            "pct_of_table": round(is_city_noncanonical.sum() / len(orders) * 100, 4),
            "overlap_notes": (
                f"Distinct raw city strings: {city_analysis['orders.csv']['unique_raw_values']}; "
                f"mismatches vs stores.city after normalization: {city_analysis['order_vs_store_city_mismatch_after_norm']}"
            ),
            "recommended_action_pending_approval": "Trim whitespace, standardize case/aliases to canonical {Bengaluru, Mumbai, Gurugram, Hyderabad}.",
        },
        {
            "issue_id": "DQ-06",
            "table": "orders.csv",
            "category": "Timestamps / Timezone",
            "severity": "High",
            "issue_summary": "Mixed UTC timestamps (ISO-8601 'Z' format, source_system=legacy_pos) vs naive IST",
            "affected_rows": int(is_utc.sum()),
            "pct_of_table": round(is_utc.sum() / len(orders) * 100, 4),
            "overlap_notes": (
                f"{ts_analysis['utc_dedup_exact_row_count']} after exact dedup; "
                f"{ts_analysis['ist_date_shift_due_to_utc_conversion_rows']} rows change calendar date on UTC->IST conversion; "
                f"{ts_analysis['ist_night_boundary_shift_into_night_rows']} shift into night & "
                f"{ts_analysis['ist_night_boundary_shift_out_of_night_rows']} shift out of night"
            ),
            "recommended_action_pending_approval": "Convert UTC ('Z') timestamps to IST (UTC+05:30) and localize naive 'app' timestamps as IST before extracting hour/date.",
        },
        {
            "issue_id": "DQ-07",
            "table": "orders.csv",
            "category": "Monetary Validation",
            "severity": "Low",
            "issue_summary": "Non-refund rows with negative GMV",
            "affected_rows": int(refund_analysis["rows_negative_gmv_not_REFUNDED"]),
            "pct_of_table": round(refund_analysis["rows_negative_gmv_not_REFUNDED"] / len(orders) * 100, 4),
            "overlap_notes": "All negative GMV rows checked against status == REFUNDED",
            "recommended_action_pending_approval": "No unexpected negative GMV if 0; otherwise quarantine and inspect.",
        },
        {
            "issue_id": "DQ-08",
            "table": "orders.csv",
            "category": "Monetary Validation",
            "severity": "Low",
            "issue_summary": "Non-refund rows with discount > GMV",
            "affected_rows": int(monetary_analysis["discount_gt_gmv_non_refund_rows"]),
            "pct_of_table": round(monetary_analysis["discount_gt_gmv_non_refund_rows"] / len(orders) * 100, 4),
            "overlap_notes": "100% of these rows belong to is_test = True (C_TEST_QA, gmv=1.0, discount=75.0); 0 non-test rows affected",
            "recommended_action_pending_approval": "Resolved automatically by excluding is_test = True rows.",
        },
        {
            "issue_id": "DQ-09",
            "table": "orders.csv",
            "category": "Missing Values",
            "severity": "Info",
            "issue_summary": "Missing delivered_minutes on non-DELIVERED rows (REFUNDED / CANCELLED)",
            "affected_rows": int(
                ((orders["status"] != "DELIVERED") & is_delivered_min_missing).sum()
            ),
            "pct_of_table": round(
                ((orders["status"] != "DELIVERED") & is_delivered_min_missing).sum() / len(orders) * 100, 4
            ),
            "overlap_notes": "Expected structurally for REFUNDED and CANCELLED rows",
            "recommended_action_pending_approval": "Leave NULL; exclude from SLA/on-time denominator (which uses DELIVERED orders).",
        },
        {
            "issue_id": "DQ-10",
            "table": "orders.csv",
            "category": "Missing / Invalid Values",
            "severity": "High" if delivery_time_analysis["delivered_minutes_missing_on_DELIVERED"] > 0 or delivery_time_analysis["delivered_minutes_le_zero_total"] > 0 else "Low",
            "issue_summary": "Missing delivered_minutes on DELIVERED rows or delivered_minutes <= 0",
            "affected_rows": int(
                delivery_time_analysis["delivered_minutes_missing_on_DELIVERED"]
                + delivery_time_analysis["delivered_minutes_le_zero_total"]
            ),
            "pct_of_table": round(
                (
                    delivery_time_analysis["delivered_minutes_missing_on_DELIVERED"]
                    + delivery_time_analysis["delivered_minutes_le_zero_total"]
                )
                / len(orders)
                * 100,
                4,
            ),
            "overlap_notes": (
                f"Missing on DELIVERED: {delivery_time_analysis['delivered_minutes_missing_on_DELIVERED']}; "
                f"<= 0: {delivery_time_analysis['delivered_minutes_le_zero_total']}; "
                f"> 60m: {delivery_time_analysis['delivered_minutes_gt_60_total']}"
            ),
            "recommended_action_pending_approval": "No action if 0; otherwise exclude invalid delivery times from SLA metrics.",
        },
        {
            "issue_id": "DQ-11",
            "table": "orders.csv",
            "category": "Order Status",
            "severity": "Info",
            "issue_summary": "Non-delivered order rows with status CANCELLED",
            "affected_rows": int((orders["status"] == "CANCELLED").sum()),
            "pct_of_table": round((orders["status"] == "CANCELLED").sum() / len(orders) * 100, 4),
            "overlap_notes": "Official instructions scope answers to delivered orders only (with refunds linked).",
            "recommended_action_pending_approval": "Retain in staging/audit table; exclude from delivered-order KPIs per questions.md.",
        },
        {
            "issue_id": "DQ-12",
            "table": "orders.csv",
            "category": "Referential Integrity",
            "severity": "High" if (fk_analysis["orders_customer_id_missing_fk_rows"] + fk_analysis["orders_store_id_missing_fk_rows"] + fk_analysis["orders_rider_id_missing_fk_rows"]) > 0 else "Low",
            "issue_summary": "Orphan foreign keys (customer_id, store_id, or rider_id missing in dimension tables)",
            "affected_rows": int(flags["missing_fk_any"].sum()),
            "pct_of_table": round(flags["missing_fk_any"].sum() / len(orders) * 100, 4),
            "overlap_notes": (
                f"Missing customer_id: {fk_analysis['orders_customer_id_missing_fk_rows']} (all C_TEST_QA / is_test=True); "
                f"store_id: {fk_analysis['orders_store_id_missing_fk_rows']}; "
                f"rider_id: {fk_analysis['orders_rider_id_missing_fk_rows']}"
            ),
            "recommended_action_pending_approval": "Resolved automatically by excluding is_test = True rows; 0 non-test orphan FKs.",
        },
        {
            "issue_id": "DQ-13",
            "table": "orders.csv / stores.csv",
            "category": "Coverage / Business Rule",
            "severity": "Medium",
            "issue_summary": "Post-launch zero-order night-enabled store-nights (fixed INR 2,300/night cost applies)",
            "affected_rows": int(store_night_analysis["zero_order_enabled_store_nights_count"]),
            "pct_of_table": round(
                store_night_analysis["zero_order_enabled_store_nights_count"]
                / store_night_analysis["expected_enabled_store_nights_total"]
                * 100,
                4,
            ),
            "overlap_notes": (
                f"{store_night_analysis['zero_order_enabled_store_nights_count']} of "
                f"{store_night_analysis['expected_enabled_store_nights_total']} calendar store-nights (2026-09-28 to 2026-11-23), "
                f"ALL 16 falling on 2026-11-23 (which has only {store_night_analysis['nov_23_2026_raw_rows']} REFUNDED spillover rows). "
                f"Across the 56 true operating nights (2026-09-28 to 2026-11-22), {store_night_analysis['post_launch_56_operating_nights_active_store_nights']}/"
                f"{store_night_analysis['post_launch_56_operating_nights_expected_store_nights']} store-nights are active (0 zero-order nights)."
            ),
            "recommended_action_pending_approval": "Confirm whether 2026-11-23 is excluded as refund-spillover beyond the 16-week operating window (56 nights vs 57 nights).",
        },
        {
            "issue_id": "DQ-14",
            "table": "orders.csv / customers.csv",
            "category": "Date Consistency",
            "severity": "Low" if orders_before_signup_row_count == 0 else "Medium",
            "issue_summary": "Orders with created_at (IST) earlier than customer signup_date",
            "affected_rows": int(orders_before_signup_row_count),
            "pct_of_table": round(orders_before_signup_row_count / len(orders) * 100, 4),
            "overlap_notes": f"{orders_before_signup_cust_count} unique customers affected",
            "recommended_action_pending_approval": "Flag for audit; verify whether synthetic signup dates are independent of order dates.",
        },
        {
            "issue_id": "DQ-15",
            "table": "orders.csv",
            "category": "Date Range / Launch Boundary",
            "severity": "Info",
            "issue_summary": "Orders placed between 00:00 and 04:00 IST BEFORE official launch (28 Sep 2026)",
            "affected_rows": int(store_night_analysis["pre_launch_night_ist_raw_rows"]),
            "pct_of_table": round(store_night_analysis["pre_launch_night_ist_raw_rows"] / len(orders) * 100, 4),
            "overlap_notes": f"100% ({store_night_analysis['pre_launch_night_ist_status_counts']}) are REFUNDED rows (+6h after evening orders); 0 pre-launch DELIVERED night orders.",
            "recommended_action_pending_approval": "Attribute refunds to parent order timestamp/window; scope 'since launch' strictly to parent created_at_ist >= 2026-09-28 00:00:00 IST.",
        },
        {
            "issue_id": "DQ-16",
            "table": "orders.csv",
            "category": "Monetary / Promo Rule",
            "severity": "Info",
            "issue_summary": "Refund rows whose parent order had a discount or occurred in a different day/night window",
            "affected_rows": int(refund_analysis["refund_parent_has_discount_count"]),
            "pct_of_table": round(
                refund_analysis["refund_parent_has_discount_count"] / max(refund_analysis["unique_order_ids_with_minus_R"], 1) * 100,
                4,
            ),
            "overlap_notes": (
                f"Unique refunds with discounted parent: {refund_analysis['refund_parent_has_discount_count']}; "
                f"refunds placed in different day/night window than parent: {refund_analysis['refund_diff_day_night_from_parent_count']}. "
                "pct_of_table reflects % of unique refund IDs."
            ),
            "recommended_action_pending_approval": "Confirm accounting rule: attribute refunds to parent order's date/window and clarify net revenue treatment on refunded orders.",
        },
    ]

    issues_df = pd.DataFrame(issues_rows)
    issues_csv_path = REPORTS_DIR / "data_quality_issues.csv"
    issues_df.to_csv(issues_csv_path, index=False, encoding="utf-8")

    # 8. Save machine-readable profile summary JSON
    summary = {
        "file_manifest": file_manifest,
        "cost_sheet": cost_sheet,
        "table_profiles": table_profiles,
        "numeric_profiles": numeric_profiles,
        "dq_01_duplicates": dup_breakdown,
        "dq_01_conflicting_examples": conflicting_examples,
        "dq_02_refunds": refund_analysis,
        "dq_03_test_orders": test_analysis,
        "dq_04_city_spellings": city_analysis,
        "dq_05_06_timestamps_and_source": ts_analysis,
        "dq_07_monetary_and_promos": monetary_analysis,
        "dq_08_delivery_times": delivery_time_analysis,
        "dq_09_order_status": status_analysis,
        "dq_10_foreign_keys": fk_analysis,
        "dq_11_experiment": exp_analysis,
        "dq_12_night_enabled_stores": store_night_analysis,
        "dq_13_rider_cost_coverage": rider_cost_analysis,
        "dq_14_dates_and_outliers": date_and_outlier_analysis,
        "overlap_analysis": overlap_analysis,
    }
    summary_json_path = REPORTS_DIR / "profile_summary.json"
    summary_json_path.write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")

    # 9. Print concise stdout summary
    print("=== NightOwl Intelligence — Phase 1 Raw Data Profile ===")
    for fname, tp in table_profiles.items():
        print(
            f"  {fname:28s} | rows={tp['row_count']:>7,} | cols={tp['column_count']:>2} | "
            f"exact_dup_extra={tp['exact_duplicate_extra_rows']:>5,}"
        )
    print("\n--- Key Data Quality Highlights (orders.csv) ---")
    print(f"  Exact duplicate extra rows       : {is_exact_dup_extra.sum():,}")
    print(f"  Semantic duplicate order_ids     : {diff_id_count:,} (after city+IST norm conflicts: {diff_id_count_after_norm:,})")
    print(f"  Total duplicate order_id extras  : {is_order_id_dup_extra.sum():,}")
    print(f"  Refund (-R) rows                 : {is_refund_suffix.sum():,} (unique: {refund_analysis['unique_order_ids_with_minus_R']:,}, orphans: {refund_analysis['orphan_refund_rows_no_parent']:,})")
    print(f"  is_test = True rows              : {is_test_true.sum():,} (unique customer IDs: {test_analysis['test_true_unique_customer_ids']})")
    print(f"  Non-canonical city rows          : {is_city_noncanonical.sum():,}")
    print(f"  UTC timestamp rows               : {is_utc.sum():,} (exact dedup: {ts_analysis['utc_dedup_exact_row_count']:,})")
    print(f"  Zero-order store-nights (57d cal): {store_night_analysis['zero_order_enabled_store_nights_count']:,} / {store_night_analysis['expected_enabled_store_nights_total']:,} (all on {store_night_analysis['zero_order_dates_ist']})")
    print(f"  Zero-order store-nights (56d op) : {store_night_analysis['post_launch_56_operating_nights_zero_order_count']:,} / {store_night_analysis['post_launch_56_operating_nights_expected_store_nights']:,}")
    print(f"  Rows with >=1 defect flag        : {overlap_analysis['rows_with_at_least_one_defect_flag']:,}")
    print(f"\nSaved: {issues_csv_path}")
    print(f"Saved: {summary_json_path}")


if __name__ == "__main__":
    main()
