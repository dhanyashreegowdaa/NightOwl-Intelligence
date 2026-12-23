"""Unit tests for Phase 2 cleaning transformations using small synthetic boundary datasets."""

from __future__ import annotations

import pandas as pd
import pytest

from src.clean_data import (
    build_store_night_calendar,
    convert_timestamps_to_ist,
    deduplicate_orders,
    derive_time_features,
    ensure_ist_once,
    reconcile_refunds,
    standardize_city,
)


def test_standardize_city_mappings_and_whitespace() -> None:
    raw = pd.Series(["bengaluru ", "Bangalore", "BLR", "Bombay", "mumbai", "Gurgaon", "gurugram", "hyderabad ", "Hyd"])
    out = standardize_city(raw)
    assert out.tolist() == [
        "Bengaluru",
        "Bengaluru",
        "Bengaluru",
        "Mumbai",
        "Mumbai",
        "Gurugram",
        "Gurugram",
        "Hyderabad",
        "Hyderabad",
    ]


def test_standardize_city_rejects_unmapped_value() -> None:
    with pytest.raises(ValueError, match="Unmapped city"):
        standardize_city(pd.Series(["Pune", "Bengaluru"]), strict=True)


def test_utc_to_ist_conversion_and_midnight_rollover() -> None:
    # 2026-09-27T18:30:00Z -> 2026-09-28 00:00:00+05:30 (midnight rollover & exact launch!)
    # 2026-09-27T22:29:59Z -> 2026-09-28 03:59:59+05:30 (still night)
    # 2026-09-27T22:30:00Z -> 2026-09-28 04:00:00+05:30 (day!)
    raw_ts = pd.Series([
        "2026-09-27T18:30:00Z",
        "2026-09-27T22:29:59Z",
        "2026-09-27T22:30:00Z",
        "2026-09-27 23:59:59",
    ])
    src = pd.Series(["legacy_pos", "legacy_pos", "legacy_pos", "app"])
    ist, is_utc = convert_timestamps_to_ist(raw_ts, source_system=src, strict_source_check=True)

    assert is_utc.tolist() == [True, True, True, False]
    assert str(ist.iloc[0]) == "2026-09-28 00:00:00+05:30"
    assert str(ist.iloc[1]) == "2026-09-28 03:59:59+05:30"
    assert str(ist.iloc[2]) == "2026-09-28 04:00:00+05:30"
    assert str(ist.iloc[3]) == "2026-09-27 23:59:59+05:30"

    # Calling ensure_ist_once again MUST NOT shift +05:30 a second time!
    ist_twice = ensure_ist_once(ist)
    assert ist_twice.tolist() == ist.tolist()


def test_night_and_launch_boundaries() -> None:
    ist_series = pd.Series(
        [
            pd.Timestamp("2026-09-27 23:59:59", tz="Asia/Kolkata"),  # pre-launch, day
            pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata"),  # post-launch, night
            pd.Timestamp("2026-09-28 03:59:59", tz="Asia/Kolkata"),  # post-launch, night
            pd.Timestamp("2026-09-28 04:00:00", tz="Asia/Kolkata"),  # post-launch, day
        ]
    )
    feats = derive_time_features(ist_series)
    assert feats["is_night"].tolist() == [False, True, True, False]
    assert feats["day_night_band"].tolist() == ["day", "night", "night", "day"]
    assert feats["is_post_launch"].tolist() == [False, True, True, True]
    assert feats["launch_period"].tolist() == ["pre_launch", "post_launch", "post_launch", "post_launch"]
    assert feats["week_number"].tolist() == [8, 9, 9, 9]


def test_exact_and_semantic_deduplication_preserves_refund_rows() -> None:
    base_row = {
        "order_id": "O100",
        "customer_id": "C1",
        "store_id": "S1",
        "rider_id": "R1",
        "city": "Bengaluru",
        "created_at": "2026-10-01 10:00:00",
        "source_system": "app",
        "status": "DELIVERED",
        "gmv": "500.0",
        "discount": "0.0",
        "delivery_fee": "15.0",
        "promo_code": "",
        "promised_minutes": "10",
        "delivered_minutes": "9.0",
        "is_test": "False",
    }
    exact_dup = dict(base_row)
    semantic_dup = {
        **base_row,
        "city": "BLR",
        "created_at": "2026-10-01T04:30:00Z",  # exact same instant as 10:00:00 IST
        "source_system": "legacy_pos",
    }
    refund_row = {
        **base_row,
        "order_id": "O100-R",
        "created_at": "2026-10-01 16:00:00",
        "status": "REFUNDED",
        "gmv": "-200.0",
        "delivery_fee": "0.0",
        "delivered_minutes": "",
    }
    df = pd.DataFrame([semantic_dup, base_row, exact_dup, refund_row])
    unique, exact_audit, sem_audit, stats = deduplicate_orders(df)

    assert stats["exact_duplicates_removed"] == 1
    assert stats["semantic_duplicates_removed"] == 1
    assert len(exact_audit) == 1
    assert len(sem_audit) == 1
    assert set(unique["order_id"]) == {"O100", "O100-R"}
    # Deterministic tie-breaker kept 'app' over 'legacy_pos'
    kept_o100 = unique.loc[unique["order_id"] == "O100"].iloc[0]
    assert kept_o100["source_system"] == "app"
    assert kept_o100["city"] == "Bengaluru"


def test_deduplication_halts_on_genuine_conflict() -> None:
    df = pd.DataFrame([
        {
            "order_id": "O200", "customer_id": "C1", "store_id": "S1", "rider_id": "R1",
            "city": "Mumbai", "created_at": "2026-10-01 10:00:00", "source_system": "app",
            "status": "DELIVERED", "gmv": "500.0", "discount": "0.0", "delivery_fee": "15.0",
            "promo_code": "", "promised_minutes": "10", "delivered_minutes": "9.0", "is_test": "False",
        },
        {
            "order_id": "O200", "customer_id": "C1", "store_id": "S1", "rider_id": "R1",
            "city": "Mumbai", "created_at": "2026-10-01 10:00:00", "source_system": "app",
            "status": "DELIVERED", "gmv": "999.0", "discount": "0.0", "delivery_fee": "15.0",
            "promo_code": "", "promised_minutes": "10", "delivered_minutes": "9.0", "is_test": "False",
        },
    ])
    with pytest.raises(ValueError, match="conflicting non-formatting values"):
        deduplicate_orders(df)


def test_refund_reconciliation_multi_partial_orphan_and_exceeding() -> None:
    delivered = pd.DataFrame([
        {
            "order_id": "O1", "customer_id": "C1", "store_id": "S1", "rider_id": "R1",
            "city": "Mumbai", "created_at_ist": pd.Timestamp("2026-10-01 01:00:00", tz="Asia/Kolkata"),
            "order_date": pd.Timestamp("2026-10-01").date(), "order_hour": 1, "week_number": 9,
            "is_night": True, "day_night_band": "night", "is_post_launch": True, "launch_period": "post_launch",
            "gross_gmv": 500.0, "discount": 0.0, "delivery_fee": 25.0, "experiment_group": "control",
        },
        {
            "order_id": "O2", "customer_id": "C2", "store_id": "S1", "rider_id": "R1",
            "city": "Mumbai", "created_at_ist": pd.Timestamp("2026-10-01 12:00:00", tz="Asia/Kolkata"),
            "order_date": pd.Timestamp("2026-10-01").date(), "order_hour": 12, "week_number": 9,
            "is_night": False, "day_night_band": "day", "is_post_launch": True, "launch_period": "post_launch",
            "gross_gmv": 300.0, "discount": 0.0, "delivery_fee": 15.0, "experiment_group": "free_delivery",
        },
    ])
    refunds = pd.DataFrame([
        # Two partial refunds for O1 (100 + 150 = 250 -> net_gmv 250)
        {
            "order_id": "O1-R", "created_at_raw": "2026-10-01 07:00:00", "source_system": "app",
            "city_raw": "Mumbai", "is_utc_raw": False,
            "created_at_ist": pd.Timestamp("2026-10-01 07:00:00", tz="Asia/Kolkata"),
            "gmv": "-100.0", "discount": "0.0", "delivery_fee": "0.0",
        },
        {
            "order_id": "O1-R", "created_at_raw": "2026-10-01 08:00:00", "source_system": "app",
            "city_raw": "Mumbai", "is_utc_raw": False,
            "created_at_ist": pd.Timestamp("2026-10-01 08:00:00", tz="Asia/Kolkata"),
            "gmv": "-150.0", "discount": "0.0", "delivery_fee": "0.0",
        },
        # Refund exceeding O2 (350 > 300)
        {
            "order_id": "O2-R", "created_at_raw": "2026-10-01 18:00:00", "source_system": "app",
            "city_raw": "Mumbai", "is_utc_raw": False,
            "created_at_ist": pd.Timestamp("2026-10-01 18:00:00", tz="Asia/Kolkata"),
            "gmv": "-350.0", "discount": "0.0", "delivery_fee": "0.0",
        },
        # Orphan refund
        {
            "order_id": "O999-R", "created_at_raw": "2026-10-01 18:00:00", "source_system": "app",
            "city_raw": "Mumbai", "is_utc_raw": False,
            "created_at_ist": pd.Timestamp("2026-10-01 18:00:00", tz="Asia/Kolkata"),
            "gmv": "-50.0", "discount": "0.0", "delivery_fee": "0.0",
        },
    ])
    ref_tx, rec, stats = reconcile_refunds(delivered, refunds)

    # Reconciled table stays strictly 1 row per delivered order (no fan-out!)
    assert len(rec) == 2
    o1 = rec.loc[rec["order_id"] == "O1"].iloc[0]
    assert o1["refund_count"] == 2
    assert o1["refund_amount"] == 250.0
    assert o1["net_gmv"] == 250.0
    assert bool(o1["refund_crossed_day_night_boundary"]) is True
    assert stats["multi_refund_parent_orders"] == 1
    assert stats["orphan_refunds"] == 1
    assert stats["refunds_exceeding_parent_gmv"] == 1
    assert bool(ref_tx.loc[ref_tx["parent_order_id"] == "O999", "is_orphan_refund"].iloc[0]) is True


def test_store_night_calendar_includes_zero_order_store_nights() -> None:
    stores = pd.DataFrame([
        {"store_id": "S1", "city": "Bengaluru", "night_enabled": True},
        {"store_id": "S2", "city": "Bengaluru", "night_enabled": False},
    ])
    delivered = pd.DataFrame([
        {
            "order_id": "O1", "store_id": "S1", "is_night": True,
            "created_at_ist": pd.Timestamp("2026-09-28 01:00:00", tz="Asia/Kolkata"),
            "order_date": pd.Timestamp("2026-09-28").date(),
        }
    ])
    cal = build_store_night_calendar(
        stores_clean=stores,
        delivered_df=delivered,
        night_store_cost_inr=2300.0,
        start_ist=pd.Timestamp("2026-09-28 00:00:00", tz="Asia/Kolkata"),
        end_exclusive_ist=pd.Timestamp("2026-09-30 00:00:00", tz="Asia/Kolkata"),  # 2 nights
    )
    # Only night-enabled store S1 included -> 2 rows (1 active, 1 zero-order!)
    assert len(cal) == 2
    assert cal["store_id"].unique().tolist() == ["S1"]
    assert int(cal["has_zero_orders"].sum()) == 1
    assert cal["fixed_store_night_cost_inr"].sum() == 4600.0
    zero_row = cal.loc[cal["has_zero_orders"]].iloc[0]
    assert pd.isna(zero_row["fixed_cost_per_order_inr"])
