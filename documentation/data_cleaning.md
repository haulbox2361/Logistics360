# LOGISTICS 360 — Phase 2: Data Cleaning

**Script:** `python/scripts/01_clean_dataco.py` → **Output:** `dataset/cleaned/logistics360_clean.csv` (UTF-8) · **Log:** `documentation/cleaning_log.json`
**Power Query entry point:** `power_bi/power_query/Clean_Orders.m`

**Why Python does the heavy cleaning:** the 164-country translation, duplicate-column proofs and row/total reconciliation are easier to test and reproduce in Python. Power Query loads the cleaned file, sets types and guards the row count. The raw CSV is never modified.

## Result: no rows removed
| Check | Raw | Cleaned |
|---|---|---|
| Rows (order items) | 180,519 | 180,519 |
| Distinct orders | 65,752 | 65,752 |
| Distinct customers | 20,652 | 20,652 |
| Gross sales | 36,784,735.01 | 36,784,734.31 (−0.70, 2-dp rounding) |
| Net sales (after discount) | 33,054,402.38 | 33,054,402.04 (−0.34, rounding) |
| Benefit (profit proxy) | 3,966,902.97 | 3,966,902.97 |
| Late-risk items / orders | 98,977 items | 98,977 items · 36,048 orders (54.82%) |
| Order dates | 2015-01-01 → 2018-01-31 | same |
| Nulls in kept columns | — | 0 |

## Cleaning decisions
| # | Problem | Why it matters | Action | Rows removed |
|---|---|---|---|---|
| 1 | Trailing/double spaces (`US Center `, `Health and Beauty `, `Baby `) in Region, Category, Department, Product | Same value would appear as separate slicer items | Trim + collapse spaces (17,925 Region cells etc.) | 0 |
| 2 | Spanish country names (`Japón`, `Estados Unidos`, `SudAfrica`) | Mixed languages; Bing map may not geocode them | Mapped to English; 164 countries before and after | 0 |
| 3 | Dates stored as text `m/d/Y H:M` | No time intelligence without true dates | Parsed to date/datetime; 0 parse failures; no ship date before order date | 0 |
| 4 | Float noise (`32.779999`) | Display and total mismatches | Rounded money to 2 dp | 0 |
| 5 | Privacy: first/last name, email, password, street, zipcode | Personal data not needed for analysis | Columns dropped (`Customer Id` kept as key) | 0 |
| 6 | Empty/constant: Product Description (100% null), Order Zipcode (86% null), Product Status, Product Image | No analytical value | Dropped | 0 |
| 7 | Redundant copies, each **proven identical in code** before dropping: Sales per customer = Order Item Total; Order Profit Per Order = Benefit per order; Category Id; Order Customer Id; Order Item Cardprod Id; Product Price | Duplicates invite double-counting and misleading names | Dropped | 0 |
| 8 | 3 rows where Customer State holds a zipcode (city/state swapped) | Bad customer geography | Flagged in `Customer State Invalid`; kept. Analysis uses Order Country/Region, not Customer State | 0 |
| 9 | 33,784 negative `Benefit` rows (min −4,274.98) | Could be errors or genuine loss-making items | **Kept.** No cost columns exist to disprove them | 0 |
| 10 | Oct-2017 onward: items per order drop 3.0 → 1.0 | Trend charts show a false sales collapse | Added `Full Structure Period` flag; trends default to Jan 2015 – Sep 2017 (your option b) | 0 |

## Renamed / calculated columns
- `Sales` → **Gross Sales** (unit price × quantity, before discount); `Order Item Total` → **Net Sales** (after discount); `Benefit per order` → **Benefit** (profit proxy, not verified profit).
- `Late_delivery_risk` → **Late Delivery Risk**. Verified meaning: actual shipping days exceed scheduled days. Not verified customer delivery.
- Calculated: **Shipping Delay Days** = actual − scheduled; **Order Date / Ship Date** (date-only); **Full Structure Period**.

## Known limitations
- Order-level risk is consistent (no order has mixed labels), so distinct-order counting is safe.
- Oct 2017 – Jan 2018 holds only 8,403 orders / $2.28M net and is structurally different; 2018 contains only January.
- `Store Latitude/Longitude` is store location, kept only for reference, not for the delivery map.
- Benefit and Benefit Ratio are labelled a profit proxy; no operating costs exist.

## How to test
1. `pip install pandas numpy`, place the raw CSV in `dataset/raw/`, run the script. It stops with an assertion error if row counts or totals diverge.
2. In Power BI, after loading `Clean_Orders`, the row count must read 180,519 (the M code errors otherwise).
