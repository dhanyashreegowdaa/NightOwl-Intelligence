-- Q11: How many raw rows have timestamps stamped in UTC?
-- Executed directly against raw data/raw/orders.csv BEFORE cleaning or deduplication.
-- Validates row-level agreement between UTC timestamp suffix and source_system = 'legacy_pos'.
WITH raw_orders AS (
    SELECT
        created_at,
        source_system,
        (created_at LIKE '%Z' OR created_at LIKE '%+00:00') AS is_utc_ts
    FROM read_csv('data/raw/orders.csv', all_varchar = true, header = true)
)
SELECT
    COUNT(*) AS total_raw_rows,
    SUM(CASE WHEN is_utc_ts THEN 1 ELSE 0 END) AS raw_utc_timestamp_rows,
    SUM(CASE WHEN NOT is_utc_ts THEN 1 ELSE 0 END) AS raw_ist_naive_rows,
    SUM(CASE WHEN source_system = 'legacy_pos' THEN 1 ELSE 0 END) AS raw_legacy_pos_rows,
    SUM(CASE WHEN source_system = 'app' THEN 1 ELSE 0 END) AS raw_app_rows,
    SUM(CASE WHEN is_utc_ts AND source_system <> 'legacy_pos' THEN 1 ELSE 0 END) AS utc_non_legacy_pos_mismatch_rows,
    SUM(CASE WHEN (NOT is_utc_ts) AND source_system = 'legacy_pos' THEN 1 ELSE 0 END) AS non_utc_legacy_pos_mismatch_rows,
    (SUM(CASE WHEN is_utc_ts THEN 1 ELSE 0 END) * 100.0) / NULLIF(COUNT(*), 0) AS raw_utc_share_pct
FROM raw_orders;
