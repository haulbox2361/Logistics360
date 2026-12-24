# LOGISTICS 360 — Phase 3: Star Schema

Diagram: `power_bi/screenshots/data_model_diagram.png` · Queries: `power_bi/power_query/*.m` · Reference build/tests: `python/scripts/02_build_star_schema.py` · Results: `documentation/model_validation.json`

## Tables and grain
| Table | Grain (one row = …) | Rows | Key | Notes |
|---|---|---|---|---|
| **FactOrderItems** | one order item | 180,519 | `Order Item ID` (PK) | `Order ID` repeats (65,752 distinct). Holds only keys + numeric facts. |
| **DimDate** | one calendar day, 2015-01-01 → 2018-12-31 | 1,461 | `Date Key` (yyyymmdd) | Covers order dates and ship dates (latest 2018-02-06). `Trend Window` column marks the Oct-2017 structure change. |
| **DimProduct** | one product | 118 | `Product ID` | Department > Category > Product, each level verified 1-to-many. |
| **DimCustomer** | one customer | 20,652 | `Customer ID` | Segment only. No names, email, address. |
| **DimGeography** | one Market + Region + Country | 167 | `Geography Key` | Country alone is not unique (United States spans 4 regions). |
| **DimShipping** | one shipping mode | 4 | `Shipping Key` | Includes the mode's scheduled days. |
| **DimPayment** | one payment type | 4 | `Payment Key` | CASH, DEBIT, PAYMENT, TRANSFER. |
| **DimStatus** | one Order Status + Delivery Status combination | 23 | `Status Key` | |

**Dimensions I did not create:** the dataset has no carrier, warehouse, vehicle, driver, or delivery-timestamp fields, so there is no DimCarrier, DimFleet or DimDelivery. `Order City/State` (3,597 cities) are left out of DimGeography to keep it at a usable grain; they aren't needed by any planned visual.

## Relationships (set in Model view)
| From (many) | To (one) | Cardinality | Filter direction | Active |
|---|---|---|---|---|
| FactOrderItems[Order Date Key] | DimDate[Date Key] | Many-to-one | Single (Dim → Fact) | **Yes** |
| FactOrderItems[Ship Date Key] | DimDate[Date Key] | Many-to-one | Single | **No** (role-playing; use `USERELATIONSHIP` in ship-date measures) |
| FactOrderItems[Customer ID] | DimCustomer[Customer ID] | Many-to-one | Single | Yes |
| FactOrderItems[Product ID] | DimProduct[Product ID] | Many-to-one | Single | Yes |
| FactOrderItems[Geography Key] | DimGeography[Geography Key] | Many-to-one | Single | Yes |
| FactOrderItems[Shipping Key] | DimShipping[Shipping Key] | Many-to-one | Single | Yes |
| FactOrderItems[Payment Key] | DimPayment[Payment Key] | Many-to-one | Single | Yes |
| FactOrderItems[Status Key] | DimStatus[Status Key] | Many-to-one | Single | Yes |

No many-to-many and no bidirectional filters. Every dimension has exactly one path to the fact, so there are no ambiguous paths.

## Why this design
- **Why one inactive ship-date relationship:** two active relationships between the same two tables are not allowed. Order date drives all standard views; ship-date views are opt-in.
- **Why `Category Label`:** "Electronics" is two categories (ID 13 under Footwear, ID 37 under Outdoors). Using the name alone would silently merge them. Use `Category Label` in visuals.
- **Why order-level fields stay in the fact:** `Late Delivery Risk`, shipping days and status are identical for every item in an order, so they are repeated per item. Order-level metrics must use `DISTINCTCOUNT([Order ID])` (Phase 4).

## Power BI implementation steps
1. **Home > Transform data > Manage Parameters**: create `FolderPath` (Text). Create `Clean_Orders` from `Clean_Orders.m`; right-click it and untick **Enable load**.
2. Add the other queries by pasting each `.m` file (New Source > Blank Query > Advanced Editor). Name each query exactly as the file name. Untick **Enable load** on nothing else.
3. **Close & Apply**, then open **Model view** and create the relationships in the table above (drag key to key; for Ship Date Key untick *Make this relationship active*).
4. **DimDate**: Table tools > *Mark as date table* on `Date`. Sort `Month Name` by `Month Number`, `Day of Week` by `Day of Week Number`, `Shipping Mode` by `Mode Scheduled Days`.
5. **Hide** all key columns in FactOrderItems (`*Key`, `Customer ID`, `Product ID`) so users can't sum or slice by them. Also hide `Unit Price`, `Discount Rate`, `Benefit Ratio`, because you'll use measures instead.
6. Keep `Order ID`, `Order Item ID` visible only if needed for drill-through.

## Validation results (all passed)
| Test | Result |
|---|---|
| Fact rows = source rows | 180,519 = 180,519 |
| `Order Item ID` unique | Yes |
| Null foreign keys | 0 |
| Dimension keys unique | All 7 dimensions |
| Orphan keys (order/ship date, customer, product) | 0 |
| Join multiplication (fact joined to all dims) | none: row count unchanged |
| Net sales by market / benefit by department / gross sales by ship mode / net sales by year | all match cleaned source |
| Distinct orders by market / order status; late orders by region | all match cleaned source |
| Orders by market sum to total orders | Yes (each order has one market) |

## Aggregation warnings (read before Phase 4)
- **Never add distinct order counts across categories or products.** The sum of per-category distinct orders is 159,523 versus 65,752 true orders, because one order can contain several categories. A visual's grand total using DISTINCTCOUNT is correct. Adding bars is not.
- **Average shipping days:** item level 3.4977 vs order level 3.5009. The difference is tiny, but the order-level version is the correct "per order" definition and I'll use it in DAX.
- **Ship-date reporting:** 2,369 orders have ship dates in 2018 (orders placed late 2017 or Jan 2018). Anything on a ship-date axis needs the inactive relationship.
- **Oct 2017 onward** contains 8,403 orders structured as single-item orders; trend visuals will default to the `Trend Window` = Jan 2015 – Sep 2017.

## Not yet tested
The `.m` files and relationships have not been run in Power BI Desktop (not available in my environment). They are guarded with row-count and key-match checks, so a mistake will stop the refresh with a clear error rather than load wrong data. If you hit an error, paste the message and I'll fix it.
