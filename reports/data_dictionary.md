# Data Dictionary — Zippto Night Owl (`data/raw/`)

All schemas, inferred DuckDB types, cardinalities, and constraints below were verified directly against `data/raw/` using [`src/profile_data.py`](../src/profile_data.py). Raw files are **read-only**.

---

## Entity-Relationship Diagram

```mermaid
erDiagram
    CUSTOMERS ||--o{ ORDERS : "places (except C_TEST_QA)"
    CUSTOMERS ||--|| EXPERIMENT_ASSIGNMENT : "assigned 1:1 on 2026-09-28"
    STORES ||--o{ ORDERS : "fulfills"
    RIDERS ||--o{ ORDERS : "delivers"
    ORDERS ||--o| ORDERS : "refund (-R) links to parent order_id"
    COST_RIDER_BY_HOUR ||--o{ ORDERS : "joins on IST hour (0-23)"

    ORDERS {
        varchar order_id PK "Non-unique in raw (3,702 dups); -R suffix = refund"
        varchar customer_id FK "C_TEST_QA (917 test rows) missing in CUSTOMERS"
        varchar store_id FK "100% valid"
        varchar rider_id FK "100% valid"
        varchar city "13 raw spellings; standardize to 4 canonical"
        timestamptz created_at "Mixed naive IST (app) & UTC Z (legacy_pos)"
        varchar source_system "app | legacy_pos"
        varchar status "DELIVERED | REFUNDED | CANCELLED"
        double gmv "Negative ONLY on REFUNDED rows"
        double discount "0.00 to 75.00"
        double delivery_fee "0.0 | 15.0 | 25.0"
        varchar promo_code "NULL/blank | SAVE15 | NIGHT15"
        bigint promised_minutes "10 | 15"
        double delivered_minutes "NULL on CANCELLED/REFUNDED; 4-27 on DELIVERED"
        boolean is_test "True (917 raw rows) | False (339,332)"
    }

    CUSTOMERS {
        varchar customer_id PK "42,000 unique"
        varchar city "4 canonical cities"
        date signup_date "2025-06-30 to 2026-08-03"
    }

    STORES {
        varchar store_id PK "28 unique (7 per city)"
        varchar city "4 canonical cities"
        boolean night_enabled "16 True (4/city) | 12 False (3/city)"
    }

    RIDERS {
        varchar rider_id PK "240 unique (60 per city)"
        varchar city "4 canonical cities"
    }

    EXPERIMENT_ASSIGNMENT {
        varchar customer_id PK,FK "42,000 unique, 1:1 with CUSTOMERS"
        varchar experiment_group "free_delivery (21,098) | control (20,902)"
        date assigned_at "Constant: 2026-09-28"
    }

    COST_RIDER_BY_HOUR {
        bigint hour PK "0 to 23 (complete)"
        double rider_cost_per_order "34.0 | 42.0 | 58.0 INR"
    }
```

---

## 1. `orders.csv` — 340,249 raw rows × 15 columns

Primary fact table containing order placements, cancellations, test records, and separate negative refund rows.

| Column | DuckDB Inferred Type | Null / Empty | Unique Values | Key / Role | Raw Values, Ranges & Quality Notes |
| --- | --- | ---: | ---: | --- | --- |
| `order_id` | `VARCHAR` | 0 | 336,547 | Candidate PK (dirty) | 3,702 duplicate extra rows (1,133 exact + 2,569 semantic). Refund rows append `-R` suffix (e.g., `O0306630-R`). |
| `customer_id` | `VARCHAR` | 0 | 40,403 | FK → `customers` | 917 raw rows use `C_TEST_QA` (missing in `customers.csv`, 100% `is_test = True`). |
| `store_id` | `VARCHAR` | 0 | 28 | FK → `stores` | 100% valid FK; all 28 stores represented. |
| `rider_id` | `VARCHAR` | 0 | 240 | FK → `riders` | 100% valid FK; all 240 riders represented. |
| `city` | `VARCHAR` | 0 | 13 | Attribute | 102,359 non-canonical rows (`Bombay`, `mumbai`, `bengaluru `, `Bangalore`, `BLR`, `Gurgaon`, `gurugram`, `hyderabad `, `Hyd`). 20,665 rows have trailing whitespace. |
| `created_at` | `TIMESTAMP WITH TIME ZONE` | 0 | 333,070 | Event timestamp | Mixed format coupled 1:1 with `source_system`: `app` = naive IST (`YYYY-MM-DD HH:MM:SS`), `legacy_pos` = UTC ISO-8601 (`YYYY-MM-DDTHH:MM:SSZ`). Parsed IST range: `2026-08-03 06:00:31+05:30` to `2026-11-23 05:03:47+05:30`. |
| `source_system` | `VARCHAR` | 0 | 2 | Metadata | `app` (238,025), `legacy_pos` (102,224). Determines timezone interpretation of `created_at`. |
| `status` | `VARCHAR` | 0 | 3 | Lifecycle state | `DELIVERED` (321,328), `REFUNDED` (10,128), `CANCELLED` (8,793). |
| `gmv` | `DOUBLE` | 0 | 105,242 | Metric (INR) | Gross Merchandise Value. Range `-3,166.67` to `4,088.40`. Negative strictly on `REFUNDED` rows; `1.0` on all `is_test = True` rows. |
| `discount` | `DOUBLE` | 0 | 5,120 | Metric (INR) | Promo discount amount. Range `0.00` to `75.00`. Positive iff `promo_code` is non-empty. |
| `delivery_fee` | `DOUBLE` | 0 | 3 | Metric (INR) | Discrete values: `0.0` (26,806), `15.0` (299,102), `25.0` (14,341). Always `0.0` on refunds. |
| `promo_code` | `VARCHAR` | 280,899 (82.56%) | 3 (incl. empty) | Attribute | Blank (280,899), `SAVE15` (53,726), `NIGHT15` (5,624). |
| `promised_minutes` | `BIGINT` | 0 | 2 | SLA target | Discrete values: `10` (307,854), `15` (32,395). |
| `delivered_minutes` | `DOUBLE` | 18,921 (5.56%) | 25 (incl. empty) | SLA actual | NULL strictly on `CANCELLED` (8,793) and `REFUNDED` (10,128). On `DELIVERED`: range `4.0` to `27.0`, median `9.0`. |
| `is_test` | `BOOLEAN` | 0 | 2 | QA flag | `False` (339,332), `True` (917 raw / 900 unique `order_id`s). |

---

## 2. `customers.csv` — 42,000 rows × 3 columns

| Column | DuckDB Inferred Type | Null / Empty | Unique Values | Key / Role | Notes |
| --- | --- | ---: | ---: | --- | --- |
| `customer_id` | `VARCHAR` | 0 | 42,000 | PK | 100% unique; 1,598 customers placed zero orders. |
| `city` | `VARCHAR` | 0 | 4 | Attribute | Canonical only: Bengaluru (14,374), Mumbai (12,641), Gurugram (7,527), Hyderabad (7,458). |
| `signup_date` | `DATE` | 0 | 400 | Date | `YYYY-MM-DD`, range `2025-06-30` to `2026-08-03`. 0 orders precede customer signup. |

---

## 3. `stores.csv` — 28 rows × 3 columns

| Column | DuckDB Inferred Type | Null / Empty | Unique Values | Key / Role | Notes |
| --- | --- | ---: | ---: | --- | --- |
| `store_id` | `VARCHAR` | 0 | 28 | PK | 100% unique; 7 stores per city (`SBEN*`, `SMUM*`, `SGUR*`, `SHYD*`). |
| `city` | `VARCHAR` | 0 | 4 | Attribute | Canonical only: 7 stores per city. |
| `night_enabled` | `BOOLEAN` | 0 | 2 | Config flag | `True` = 16 (4/city: indices `00–03`), `False` = 12 (3/city: indices `04–06`). |

---

## 4. `riders.csv` — 240 rows × 2 columns

| Column | DuckDB Inferred Type | Null / Empty | Unique Values | Key / Role | Notes |
| --- | --- | ---: | ---: | --- | --- |
| `rider_id` | `VARCHAR` | 0 | 240 | PK | 100% unique; 60 riders per city. |
| `city` | `VARCHAR` | 0 | 4 | Attribute | Canonical only: 60 riders per city. |

---

## 5. `experiment_assignment.csv` — 42,000 rows × 3 columns

| Column | DuckDB Inferred Type | Null / Empty | Unique Values | Key / Role | Notes |
| --- | --- | ---: | ---: | --- | --- |
| `customer_id` | `VARCHAR` | 0 | 42,000 | PK, FK → `customers` | Exact 1:1 coverage with `customers.csv`. |
| `experiment_group` | `VARCHAR` | 0 | 2 | Treatment arm | `free_delivery` (21,098; 50.2333%), `control` (20,902; 49.7667%). |
| `assigned_at` | `DATE` | 0 | 1 | Assignment date | Constant: `2026-09-28` (official launch date). |

---

## 6. `cost_rider_by_hour.csv` — 24 rows × 2 columns

| Column | DuckDB Inferred Type | Null / Empty | Unique Values | Key / Role | Notes |
| --- | --- | ---: | ---: | --- | --- |
| `hour` | `BIGINT` | 0 | 24 | PK | Complete 0–23 IST hour-of-day mapping. |
| `rider_cost_per_order` | `DOUBLE` | 0 | 3 | Cost (INR) | `58.0` (hours 0–3), `42.0` (hours 4–5, 22–23), `34.0` (hours 6–21). |

---

## 7. `cost_sheet.json` — Business Cost Parameters

| Key | Value | Definition |
| --- | ---: | --- |
| `gross_margin_on_goods` | `0.22` | 22% margin applied to `(GMV - discount)` |
| `packaging_cost_per_order` | `7.0` | INR 7.00 per order |
| `night_store_cost_per_store_per_night_inr` | `2300.0` | INR 2,300.00 per night-enabled store per night (00:00–04:00 IST) since launch, spread over that store-night's orders |
| `notes` | text | "Net revenue = 22% of (GMV - discount) + delivery fee. Night store cost applies to night-enabled stores for every night (00:00-04:00 IST) since launch, spread over that store-night's orders." |
