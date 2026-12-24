# LOGISTICS 360 — Phase 4: DAX Measure Library

Files: `power_bi/dax/measures.dax` (copy-paste) · `documentation/dax_expected_values.csv` (reference numbers) · generator `python/scripts/03_generate_dax_library.py`

> **Status:** expected values below were computed from the model tables in pandas. The DAX itself has **not been run in Power BI Desktop** — use the 'Validate' line of each measure to confirm it on your machine. Report any mismatch and I will fix the measure.

## Setup
1. **Home > Enter data** → create a table named `_Measures` with one column, load it, then hide that column. (A dedicated measures table keeps the field list clean.)
2. Select `_Measures`, then **Modeling > New measure** for each measure below, and set the **Format** shown (Measure tools > Format).
3. For every numeric column in `FactOrderItems`, set **Summarization = Don't summarize** and hide it (update to Phase 3 step 5), so report builders can't create implicit, unvalidated measures.
4. Create the three calculated columns on **DimCustomer**; set `Order Frequency Band` to *sort by* `Order Frequency Band Sort`.
5. Display folders: set each measure's *Display folder* to the group heading used below.

## Design decisions
- **Headline sales = Net Sales** (after discount), because the dataset's Benefit and Benefit Ratio are calculated on it. Gross Sales is kept as a separate measure. Cards read *Net Sales*.
- **Orders** are always `DISTINCTCOUNT([Order ID])`. **Order-level facts** (late flag, shipping days) are evaluated per order so large baskets are not over-weighted.
- **Benefit** is a profit proxy: never called profit or margin.
- No currency symbol: the dataset does not state its currency.
- Nothing here uses `Late Delivery Risk` as a prediction; it is the after-shipment flag (actual days > scheduled days).
- Predictive measures (page 5) are added in Phase 9 when the prediction table exists.

## 1 Core Sales

### Total Orders
*Measure* · Format: `#,0`

```dax
Total Orders =
DISTINCTCOUNT ( FactOrderItems[Order ID] )
```
- **Meaning:** Number of distinct orders. Each order can contain 1-5 items, so rows are NOT orders.
- **Validate:** Expected 65,752 (no filter). Must NOT equal row count 180,519. LATAM / 2016: Market = LATAM: 17,181; Order Year = 2016: 20,859.

### Total Order Items
*Measure* · Format: `#,0`

```dax
Total Order Items =
COUNTROWS ( FactOrderItems )
```
- **Meaning:** Number of order lines (items) sold.
- **Validate:** Expected 180,519 (no filter).

### Gross Sales
*Measure* · Format: `#,0.00`

```dax
Gross Sales =
SUM ( FactOrderItems[Gross Sales] )
```
- **Meaning:** Unit price x quantity BEFORE discount. This is the dataset's original 'Sales' column.
- **Validate:** Expected 36,784,734.31.

### Net Sales
*Measure* · Format: `#,0.00`

```dax
Net Sales =
SUM ( FactOrderItems[Net Sales] )
```
- **Meaning:** Value after discount (original 'Order Item Total'). **This is the headline sales figure on the dashboards** because the dataset's Benefit is computed on it. Currency is not stated in the data, so no symbol is added.
- **Validate:** Expected 33,054,402.04. LATAM / 2016: Market = LATAM: 9,235,761.99; Order Year = 2016: 11,055,996.64.

### Total Discount
*Measure* · Format: `#,0.00`

```dax
Total Discount =
SUM ( FactOrderItems[Discount Amount] )
```
- **Meaning:** Money given away in discounts.
- **Validate:** Expected 3,730,378.40. Check: Gross Sales - Net Sales is about equal (rounding aside).

### Total Quantity
*Measure* · Format: `#,0`

```dax
Total Quantity =
SUM ( FactOrderItems[Quantity] )
```
- **Meaning:** Units sold.
- **Validate:** Expected 384,079.

### Total Benefit
*Measure* · Format: `#,0.00`

```dax
Total Benefit =
SUM ( FactOrderItems[Benefit] )
```
- **Meaning:** Sum of the dataset's 'Benefit per order' (a profit PROXY: no cost or expense columns exist). Label it 'Benefit', never 'Profit'.
- **Validate:** Expected 3,966,902.97.

### Unique Customers
*Measure* · Format: `#,0`

```dax
Unique Customers =
DISTINCTCOUNT ( FactOrderItems[Customer ID] )
```
- **Meaning:** Customers who placed at least one order in the current selection.
- **Validate:** Expected 20,652. LATAM / 2016: Market = LATAM: 9,325; Order Year = 2016: 10,222.

### Number of Products
*Measure* · Format: `#,0`

```dax
Number of Products =
DISTINCTCOUNT ( FactOrderItems[Product ID] )
```
- **Meaning:** Distinct products sold in the selection (not the catalogue size).
- **Validate:** Expected 118.

### Average Order Value
*Measure* · Format: `#,0.00`

```dax
Average Order Value =
DIVIDE ( [Net Sales], [Total Orders] )
```
- **Meaning:** Average net value of one order (not one item).
- **Validate:** Expected 502.71. Equals Net Sales / Total Orders on any filter.

### Avg Items per Order
*Measure* · Format: `0.00`

```dax
Avg Items per Order =
DIVIDE ( [Total Order Items], [Total Orders] )
```
- **Meaning:** Basket size. Useful context for the Oct-2017 structure change (falls from ~3.0 to ~1.0).
- **Validate:** Expected 2.75.

### Avg Discount Rate
*Measure* · Format: `0.0%`

```dax
Avg Discount Rate =
AVERAGE ( FactOrderItems[Discount Rate] )
```
- **Meaning:** Simple average of the item discount rate (each item counts equally).
- **Validate:** Expected 10.17%.

### Discount % of Gross Sales
*Measure* · Format: `0.0%`

```dax
Discount % of Gross Sales =
DIVIDE ( [Total Discount], [Gross Sales] )
```
- **Meaning:** Value-weighted discount: how much of gross sales was given away. Differs from Avg Discount Rate because big-ticket items weigh more.
- **Validate:** Expected 10.14%.

### Benefit per Order
*Measure* · Format: `#,0.00`

```dax
Benefit per Order =
DIVIDE ( [Total Benefit], [Total Orders] )
```
- **Meaning:** Average benefit (profit proxy) earned by one order.
- **Validate:** Expected 60.33.

### Benefit to Net Sales Ratio
*Measure* · Format: `0.0%`

```dax
Benefit to Net Sales Ratio =
DIVIDE ( [Total Benefit], [Net Sales] )
```
- **Meaning:** Benefit as a share of net sales. **Not a profit margin**: Benefit has no validated cost definition. Name it exactly this on visuals.
- **Validate:** Expected 12.00%.

### Loss-Making Items
*Measure* · Format: `#,0`

```dax
Loss-Making Items =
CALCULATE ( COUNTROWS ( FactOrderItems ), FactOrderItems[Benefit] < 0 )
```
- **Meaning:** Items whose Benefit is negative. Kept in the data because there is no evidence they are errors.
- **Validate:** Expected 33,784.

### Loss-Making Item %
*Measure* · Format: `0.0%`

```dax
Loss-Making Item % =
DIVIDE ( [Loss-Making Items], [Total Order Items] )
```
- **Meaning:** Share of items with negative benefit.
- **Validate:** Expected 18.71%.

## 2 Delivery & Risk

### Late Risk Orders
*Measure* · Format: `#,0`

```dax
Late Risk Orders =
CALCULATE (
    DISTINCTCOUNT ( FactOrderItems[Order ID] ),
    FactOrderItems[Late Delivery Risk] = 1
)
```
- **Meaning:** Orders flagged late: actual shipping days exceeded scheduled days (a flag computed after shipping, not verified customer delivery). The flag is identical for every item of an order (verified), so counting distinct orders is safe.
- **Validate:** Expected 36,048. First Class: 9,602.

### Late Risk %
*Measure* · Format: `0.0%`

```dax
Late Risk % =
DIVIDE ( [Late Risk Orders], [Total Orders] )
```
- **Meaning:** Share of orders flagged late-risk. Canceled shipments count as NOT late in the source data.
- **Validate:** Expected 54.82%. First Class: 95.27%; LATAM: 54.36%.

### Not Late-Risk Orders
*Measure* · Format: `#,0`

```dax
Not Late-Risk Orders =
[Total Orders] - [Late Risk Orders]
```
- **Meaning:** Complement of Late Risk Orders: on-time, ahead of schedule, or canceled shipping. Used for the donut.
- **Validate:** Expected 29,704; Late + Not Late must equal Total Orders on every filter.

### Late Risk % (excl. Canceled Shipping)
*Measure* · Format: `0.0%`

```dax
Late Risk % (excl. Canceled Shipping) =
VAR _eligible =
    CALCULATE ( [Total Orders], DimStatus[Delivery Status] <> "Shipping canceled" )
RETURN
    DIVIDE ( [Late Risk Orders], _eligible )
```
- **Meaning:** Late share among orders whose shipping was not canceled: a fairer view because canceled shipments can never be flagged late.
- **Validate:** Expected 57.31%. Must be >= Late Risk %.

### Avg Shipping Days (Actual)
*Measure* · Format: `0.00`

```dax
Avg Shipping Days (Actual) =
AVERAGEX (
    VALUES ( FactOrderItems[Order ID] ),
    CALCULATE ( MAX ( FactOrderItems[Shipping Days Actual] ) )
)
```
- **Meaning:** Average actual shipping days PER ORDER (shipping days repeat on every item, so a plain AVERAGE would over-weight big baskets). Elapsed time from order to shipment, not to customer delivery.
- **Validate:** Expected 3.5009. First Class: 2.0000.

### Avg Scheduled Days
*Measure* · Format: `0.00`

```dax
Avg Scheduled Days =
AVERAGEX (
    VALUES ( FactOrderItems[Order ID] ),
    CALCULATE ( MAX ( FactOrderItems[Shipping Days Scheduled] ) )
)
```
- **Meaning:** Average promised shipping window per order.
- **Validate:** Expected 2.9342.

### Avg Delay Days
*Measure* · Format: `0.00;-0.00;0.00`

```dax
Avg Delay Days =
AVERAGEX (
    VALUES ( FactOrderItems[Order ID] ),
    CALCULATE ( MAX ( FactOrderItems[Shipping Delay Days] ) )
)
```
- **Meaning:** Average (actual - scheduled) days per order. Positive = slower than scheduled, negative = faster.
- **Validate:** Expected 0.5667. Equals Avg Shipping Days - Avg Scheduled Days.

### Orders Shipped
*Measure* · Format: `#,0`

```dax
Orders Shipped =
CALCULATE (
    DISTINCTCOUNT ( FactOrderItems[Order ID] ),
    USERELATIONSHIP ( FactOrderItems[Ship Date Key], DimDate[Date Key] )
)
```
- **Meaning:** Orders counted by SHIP date instead of order date (uses the inactive relationship). Every order has a single ship date (verified).
- **Validate:** Expected 2,369 for calendar year 2018 on DimDate; compare with Total Orders for 2018 (2,123), which uses order date.

## 3 Customers

### Avg Orders per Customer
*Measure* · Format: `0.00`

```dax
Avg Orders per Customer =
DIVIDE ( [Total Orders], [Unique Customers] )
```
- **Meaning:** Average number of orders per active customer in the selection.
- **Validate:** Expected 3.1838. LATAM / 2016: Market = LATAM: 1.842; Order Year = 2016: 2.041.

### Customer Lifetime Orders
*Calculated column on DimCustomer* · Format: `0`

```dax
Customer Lifetime Orders =
CALCULATE ( DISTINCTCOUNT ( FactOrderItems[Order ID] ) )
```
- **Meaning:** Orders a customer placed across ALL data (static: does not react to slicers). Feeds the frequency bands.
- **Validate:** Min 1, max 15, mean 3.18 across 20,652 customers.

### Order Frequency Band
*Calculated column on DimCustomer* · Format: `Text`

```dax
Order Frequency Band =
SWITCH (
    TRUE (),
    DimCustomer[Customer Lifetime Orders] = 1, "1 order",
    DimCustomer[Customer Lifetime Orders] <= 3, "2-3 orders",
    DimCustomer[Customer Lifetime Orders] <= 5, "4-5 orders",
    DimCustomer[Customer Lifetime Orders] <= 10, "6-10 orders",
    "11+ orders"
)
```
- **Meaning:** Groups customers by how often they buy. Use it as the axis of the 'Customer order frequency' chart with Unique Customers as the value.
- **Validate:** Expected customers per band: 1 order: 8,884, 2-3 orders: 3,351, 4-5 orders: 4,496, 6-10 orders: 3,805, 11+ orders: 116 (sum 20,652).

### Order Frequency Band Sort
*Calculated column on DimCustomer* · Format: `0`

```dax
Order Frequency Band Sort =
SWITCH (
    TRUE (),
    DimCustomer[Customer Lifetime Orders] = 1, 1,
    DimCustomer[Customer Lifetime Orders] <= 3, 2,
    DimCustomer[Customer Lifetime Orders] <= 5, 3,
    DimCustomer[Customer Lifetime Orders] <= 10, 4,
    5
)
```
- **Meaning:** Sort key: set 'Sort by column' of Order Frequency Band to this.
- **Validate:** Bands appear in order 1, 2-3, 4-5, 6-10, 11+.

## 4 Time Intelligence

### Net Sales Previous Month
*Measure* · Format: `#,0.00`

```dax
Net Sales Previous Month =
CALCULATE ( [Net Sales], DATEADD ( DimDate[Date], -1, MONTH ) )
```
- **Meaning:** Net sales of the month before the one in context. Works because DimDate is a complete, marked date table.
- **Validate:** Net Sales Previous Month in Dec 2016 = 941,197.35; in Jan 2015 = BLANK (no Dec 2014 data).

### Net Sales MoM Growth %
*Measure* · Format: `+0.0%;-0.0%;0.0%`

```dax
Net Sales MoM Growth % =
VAR _prev = [Net Sales Previous Month]
RETURN
    DIVIDE ( [Net Sales] - _prev, _prev )
```
- **Meaning:** Month-over-month change in net sales. Blank when there is no previous month.
- **Validate:** Dec 2016 = -0.97% (932,112.88 vs 941,197.35).

### Net Sales Previous Year
*Measure* · Format: `#,0.00`

```dax
Net Sales Previous Year =
CALCULATE ( [Net Sales], SAMEPERIODLASTYEAR ( DimDate[Date] ) )
```
- **Meaning:** Net sales for the same period one year earlier.
- **Validate:** Year 2016 -> Net Sales Previous Year = 11,089,543.43; Year 2015 -> BLANK.

### Net Sales YoY Growth %
*Measure* · Format: `+0.0%;-0.0%;0.0%`

```dax
Net Sales YoY Growth % =
VAR _prev = [Net Sales Previous Year]
RETURN
    DIVIDE ( [Net Sales] - _prev, _prev )
```
- **Meaning:** Year-over-year change. Valid for 2016 vs 2015 (both full years). 2017 and Jan 2018 are affected by the structure change (see Data Structure Note).
- **Validate:** Year 2016 = -0.30% (11,055,996.64 vs 11,089,543.43); Year 2015 = BLANK. Do not interpret 2017 as a business decline.

### Data Structure Note
*Measure* · Format: `Text`

```dax
Data Structure Note =
IF (
    MAX ( FactOrderItems[Order Date Key] ) > 20170930,
    "Note: from Oct 2017 the source data holds single-item orders only, so sales totals are not comparable with earlier months.",
    BLANK ()
)
```
- **Meaning:** Warning text for a subtitle/text box. Shows only when the selected data includes orders after 30 Sep 2017 (judges data actually present, not the slicer range).
- **Validate:** No filter -> shows the note. Filter Trend Window = 'Jan 2015 - Sep 2017' -> BLANK.

## 5 Contribution & Ranking

### Net Sales Contribution %
*Measure* · Format: `0.0%`

```dax
Net Sales Contribution % =
DIVIDE ( [Net Sales], CALCULATE ( [Net Sales], ALLSELECTED () ) )
```
- **Meaning:** Share of net sales within what the user has selected with slicers/filters (ALLSELECTED keeps slicers, ignores the visual's own axis).
- **Validate:** Market bars must add to 100%. Top market Europe: 29.55%.

### Orders Contribution %
*Measure* · Format: `0.0%`

```dax
Orders Contribution % =
DIVIDE ( [Total Orders], CALCULATE ( [Total Orders], ALLSELECTED () ) )
```
- **Meaning:** Share of orders within the current selection. Adds to 100% across markets or regions (an order has one market). **Do not use across categories/products**: an order can contain several.
- **Validate:** By Market the bars sum to 100%. LATAM = 26.13%.

### Top Market
*Measure* · Format: `Text`

```dax
Top Market =
CONCATENATEX (
    TOPN ( 1, ALLSELECTED ( DimGeography[Market] ), [Net Sales], DESC ),
    DimGeography[Market], ", "
)
```
- **Meaning:** Name of the market with the highest net sales in the selection (page 4 card).
- **Validate:** Expected 'Europe' (9,769,198.23).

### Top Region
*Measure* · Format: `Text`

```dax
Top Region =
CONCATENATEX (
    TOPN ( 1, ALLSELECTED ( DimGeography[Region] ), [Net Sales], DESC ),
    DimGeography[Region], ", "
)
```
- **Meaning:** Region with the highest net sales.
- **Validate:** Expected 'Western Europe'.

### Top Country
*Measure* · Format: `Text`

```dax
Top Country =
CONCATENATEX (
    TOPN ( 1, ALLSELECTED ( DimGeography[Country] ), [Net Sales], DESC ),
    DimGeography[Country], ", "
)
```
- **Meaning:** Country with the highest net sales.
- **Validate:** Expected 'United States'.

### Top Product
*Measure* · Format: `Text`

```dax
Top Product =
CONCATENATEX (
    TOPN ( 1, ALLSELECTED ( DimProduct[Product] ), [Net Sales], DESC ),
    DimProduct[Product], ", "
)
```
- **Meaning:** Best-selling product by net sales.
- **Validate:** Expected 'Field & Stream Sportsman 16 Gun Fire Safe'.

### Top Product Sales
*Measure* · Format: `#,0.00`

```dax
Top Product Sales =
MAXX ( ALLSELECTED ( DimProduct[Product] ), [Net Sales] )
```
- **Meaning:** Net sales of the best product in the selection.
- **Validate:** Expected 6,226,935.12.

### Top Region Sales
*Measure* · Format: `#,0.00`

```dax
Top Region Sales =
MAXX ( ALLSELECTED ( DimGeography[Region] ), [Net Sales] )
```
- **Meaning:** Net sales of the best region.
- **Validate:** Expected 5,296,002.84.

### Product Sales Rank
*Measure* · Format: `0`

```dax
Product Sales Rank =
RANKX ( ALLSELECTED ( DimProduct[Product] ), [Net Sales], , DESC, DENSE )
```
- **Meaning:** Rank 1 = best product. For 'Top 10' and 'Bottom 10' visuals use the visual's Top N filter on Net Sales (Top 10 / Bottom 10) instead of rank measures.
- **Validate:** Rank 1 must be 'Field & Stream Sportsman 16 Gun Fire Safe'.

## Cross-measure integrity tests (run these once)
| Test | Expected |
|---|---|
| Late Risk Orders + Not Late-Risk Orders = Total Orders | true under every slicer combination |
| Gross Sales − Total Discount ≈ Net Sales | within ~0.1% (cent rounding) |
| Sum of Net Sales by Market = card Net Sales | 33,054,402.04 |
| Sum of Orders by Market = Total Orders card | 65,752 (an order has one market) |
| Sum of Orders by Category ≠ Total Orders card | expected; the card shows 65,752 (an order may span categories) |
| Avg Shipping Days − Avg Scheduled Days = Avg Delay Days | true |
| Empty selection (e.g. a slicer combination with no data) | ratios show BLANK, never an error or 0/0 |
| Page filter Trend Window = 'Jan 2015 - Sep 2017' | Data Structure Note is blank |

## Reference values (no filter)
| Measure | Expected |
|---|---|
| Total Orders | 65,752 |
| Total Order Items | 180,519 |
| Net Sales | 33,054,402.04 |
| Gross Sales | 36,784,734.31 |
| Total Benefit | 3,966,902.97 |
| Unique Customers | 20,652 |
| Late Risk Orders | 36,048 |
| Late Risk % | 54.82% |
| Benefit to Net Sales Ratio | 12.00% |
| Discount % of Gross Sales | 10.14% |
| Avg Shipping Days (Actual) | 3.5009 |

Full table (5 filter contexts + time/rank checks): `documentation/dax_expected_values.csv`.