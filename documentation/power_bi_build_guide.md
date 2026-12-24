# LOGISTICS 360: Power BI Build Guide (step by step)

**Honest status:** I cannot create or test a `.pbix` in my environment, so the file is **not included**. Everything needed to build it in about 2–3 hours is ready: tested data tables, M code, a DAX library with expected values, a theme, layout coordinates and icons. The website in `web/` is the visual blueprint: build each Power BI page to match the same page on the website.

**Needs:** Power BI Desktop (free, Windows). Download from the Microsoft Store.

---
## Step 1: Get the data files
The large CSVs are not stored in Git. Re-create them (about 2 minutes):
```bash
pip install -r python/requirements.txt
# put DataCoSupplyChainDataset.csv (Kaggle) into dataset/raw/
python python/scripts/01_clean_dataco.py        # -> dataset/cleaned/
python python/scripts/02_build_star_schema.py   # -> dataset/model/ (fact + 7 dimensions)
python python/scripts/06_train_model.py         # -> dataset/predictions/order_risk_predictions.csv
```

## Step 2: Load the tables (Option A, simplest)
Home > **Get data > Text/CSV**, one file at a time, then **Transform data** only to set types:

| File (dataset/model/) | Table name | Set types |
|---|---|---|
| FactOrderItems.csv | FactOrderItems | all `*Key`, IDs = Whole number; money columns = Fixed decimal; `Discount Rate`, `Benefit Ratio` = Decimal |
| DimDate.csv | DimDate | `Date` = Date; keys = Whole number |
| DimProduct / DimCustomer / DimGeography / DimShipping / DimPayment / DimStatus | same name | keys = Whole number |
| dataset/predictions/order_risk_predictions.csv | Predictions | `order_date` = Date; `predicted_probability` = Decimal; `actual_late_risk`, `predicted_late_risk` = Whole number |

*Option B (Power Query M):* paste the files in `power_bi/power_query/` as in `documentation/data_model.md`. Same result, but it needs the cleaned CSV and a `FolderPath` parameter.

## Step 3: Model view
1. Create these relationships (drag key to key). All **many-to-one, single direction**:

| From (many) | To (one) | Active |
|---|---|---|
| FactOrderItems[Order Date Key] | DimDate[Date Key] | Yes |
| FactOrderItems[Ship Date Key] | DimDate[Date Key] | **No** (untick "Make this relationship active") |
| FactOrderItems[Customer ID] | DimCustomer[Customer ID] | Yes |
| FactOrderItems[Product ID] | DimProduct[Product ID] | Yes |
| FactOrderItems[Geography Key] | DimGeography[Geography Key] | Yes |
| FactOrderItems[Shipping Key] | DimShipping[Shipping Key] | Yes |
| FactOrderItems[Payment Key] | DimPayment[Payment Key] | Yes |
| FactOrderItems[Status Key] | DimStatus[Status Key] | Yes |

2. **Predictions has no relationship** (Order ID repeats in the fact table, so linking would be ambiguous). It uses its own columns.
3. DimDate: **Table tools > Mark as date table** on `Date`. Sort `Month Name` by `Month Number`; `Day of Week` by `Day of Week Number`; `Shipping Mode` (DimShipping) by `Mode Scheduled Days`.
4. Hide all key columns and every numeric column in FactOrderItems; set their Summarization to **Don't summarize**.

## Step 4: Measures
1. **Home > Enter data**, create a table `_Measures`, load it, hide its column.
2. Paste every measure from `power_bi/dax/measures.dax` (select `_Measures`, then Modeling > New measure). Set formats from `documentation/dax_measures.md`.
3. On **DimCustomer** create the 3 calculated columns listed there (lifetime orders, frequency band, band sort).
4. Add these prediction measures (table `_Measures`):
```dax
Avg Predicted Risk = AVERAGE ( Predictions[predicted_probability] )
Actual Late Rate = AVERAGE ( Predictions[actual_late_risk] )
Predicted Late Orders = CALCULATE ( COUNTROWS ( Predictions ), Predictions[predicted_late_risk] = 1 )
High-Risk Orders = CALCULATE ( COUNTROWS ( Predictions ), Predictions[risk_band] = "High" )
Orders Scored = COUNTROWS ( Predictions )
```
5. **Test it:** compare the card values with `documentation/dax_expected_values.csv` (for example Total Orders = 65,752; Net Sales = 33,054,402.04; Late Risk % = 54.82%).

## Step 5: Theme and canvas
1. **View > Themes > Browse for themes** > `power_bi/theme/LOGISTICS_360_theme.json`.
2. Format page > Canvas settings > Type **Custom**, 1280 × 720. Page background `#F6F6F6`.
3. Insert the left rail as a rectangle `#E7E7E7` (x 0, y 0, 96 × 720). Add the 5 page buttons using the SVG icons in `power_bi/theme/icons/` (Insert > Buttons > Navigator > Page navigator also works). Selected state fill `#B4D6F9`.
4. Positions come from `power_bi/theme/layout_spec.json`: KPI tiles at y 64 (182 × 84), chart cards at y 158 and 437 (373.3 × 267), columns at x 108 / 493.3 / 878.7.
5. Build page 1 fully, then **duplicate the page** four times and change only the content.

## Step 6: The five pages (mirror the website)
KPI tile = rounded rectangle `#E1E3E8` + Card visual + small column chart (no axes, grey bars; highest green, lowest red via conditional formatting).

**Page 1 Overview**: KPIs: Total Orders · Net Sales · Average Order Value · Total Benefit · Late Risk % · Avg Shipping Days (Actual).

| Slot | Visual | Fields |
|---|---|---|
| R1C1 | Line chart | X `DimDate[Year-Month]` (sort by `Year-Month Key`), Y `[Net Sales]`. Page filter `DimDate[Trend Window]` = "Jan 2015 - Sep 2017" |
| R1C2 | Donut | Values `[Late Risk Orders]`, `[Not Late-Risk Orders]`. Inner radius 90%. Light blue = not late |
| R1C3 | Bar | `DimStatus[Order Status]`, `[Total Orders]` |
| R2C1 | Bar | `DimGeography[Market]`, `[Net Sales]` |
| R2C2 | Bar | `DimGeography[Region]`, `[Net Sales]`, Top N 8 |
| R2C3 | Bar | `DimProduct[Category Label]`, `[Net Sales]`, Top N 8 |

**Page 2 Sales & Products**: KPIs: Net Sales · Total Quantity · Average Order Value · Avg Discount Rate · Total Benefit · Number of Products.
Visuals: Line `DimDate[Year-Month]` × `[Net Sales]` · Bar `DimProduct[Department]` × `[Net Sales]` · Bar Top 10 `DimProduct[Product]` × `[Net Sales]` · Bar Bottom 10 (Top N, Bottom 10) · Column `FactOrderItems[Discount Rate]` (Don't summarize) × a new measure `Benefit per Item = DIVIDE ( [Total Benefit], [Total Order Items] )` · Bar `DimGeography[Market]` × `[Net Sales]`.

**Page 3 Delivery**: KPIs: Total Orders · Late Risk Orders · Late Risk % · Avg Shipping Days · Avg Scheduled Days · Avg Delay Days.
Visuals: Donut (late / not late) · Bar `DimShipping[Shipping Mode]` × `[Late Risk %]` · Bar `DimGeography[Region]` × `[Late Risk %]` (Top N 8, filter Total Orders ≥ 50) · Bar `DimShipping[Shipping Mode]` × `[Total Orders]` · Column `FactOrderItems[Shipping Days Actual]` × `[Total Orders]` · Bar `DimStatus[Order Status]` × `[Total Orders]`.
> The late flag is the dataset's `Late_delivery_risk` (actual days above scheduled days), not verified customer delivery. Say so in a tooltip or text box.

**Page 4 Customers & Regions**: KPIs: Unique Customers · Total Orders · Avg Orders per Customer · Net Sales · Top Market · Top Region.
Visuals: Bar Market × `[Net Sales]` · Bar Market × `[Total Orders]` · Bar Top 10 `DimGeography[Country]` × `[Net Sales]` · Bar `DimCustomer[Customer Segment]` × `[Net Sales]` · Bar `DimCustomer[Order Frequency Band]` × `[Unique Customers]` · Bar Region × `[Net Sales]` Top N 8. Optional map: `DimGeography[Country]` (set Data category = Country) × `[Net Sales]`.

**Page 5 Predictions** (all visuals use the `Predictions` table; add a **page filter `Predictions[split]` = test**):
KPIs (Enter data table `ModelMetrics`, or type into cards): Orders tested 23,989 · Accuracy 0.717 · ROC-AUC 0.769 · Precision 0.846 · Recall 0.590 · F1 0.696.

| Slot | Visual | Source |
|---|---|---|
| R1C1 | Bar: model comparison | Enter-data table below |
| R1C2 | Matrix: confusion matrix | rows `actual_late_risk`, columns `predicted_late_risk`, values `[Orders Scored]` (expected: 9,462 / 1,407 / 5,373 / 7,747) |
| R1C3 | Bar: feature importance | Enter-data table below |
| R2C1 | Bar | `Predictions[shipping_mode]` × `[Avg Predicted Risk]` |
| R2C2 | Bar | `Predictions[market]` × `[Avg Predicted Risk]` |
| R2C3 | Matrix + conditional formatting | rows `shipping_mode`, columns `market`, values `[Avg Predicted Risk]` (colour scale light blue → dark blue) |

Model comparison table (Enter data → `ModelCompare`):

| Model | ROC-AUC | Accuracy | Precision | Recall | F1 |
|---|---|---|---|---|---|
| Majority class (baseline) | 0.500 | 0.547 | 0.547 | 1.000 | 0.707 |
| Shipping-mode rule (baseline) | 0.728 | 0.693 | 0.845 | 0.536 | 0.656 |
| Logistic Regression | 0.745 | 0.701 | 0.843 | 0.557 | 0.671 |
| Random Forest | 0.767 | 0.718 | 0.853 | 0.586 | 0.695 |
| XGBoost | 0.768 | 0.717 | 0.846 | 0.591 | 0.696 |

Feature importance (Enter data → `FeatureImportance`, permutation importance):

| Feature | Importance |
|---|---|
| shipping mode | 0.1941 |
| hour | 0.0463 |
| payment type | 0.0090 |
| scheduled days | 0.0016 |
| net sales | 0.0011 |
| quantity | 0.0011 |
| market | 0.0010 |
| dow | 0.0002 |

Label every prediction visual "Model estimate, not a live prediction".

## Step 7: Interactivity
- **Slicers:** Year (`DimDate[Year]`, tile style), Market, Shipping Mode (dropdowns). Use **View > Sync slicers** to carry them across pages 1–4. Do not add them to page 5.
- **Reset button:** make a bookmark of the default state (View > Bookmarks, untick "Data" only if you want to keep filters; otherwise tick it), then Insert > Buttons > Bookmark.
- **Drill-through:** new page "Product details", drag `DimProduct[Product]` into Drill-through fields; add a card, a line chart and a table.
- **Tooltips:** new page, Page information > Allow use as tooltip, size 320 × 200, then set it as the tooltip of the main charts.
- **Cross-filtering** is on by default. Turn it off between visuals where it confuses (Format > Edit interactions).

## Step 8: Quality check
- [ ] Every KPI matches `dax_expected_values.csv`.
- [ ] Orders by market add up to Total Orders. Orders by **category** do not (expected).
- [ ] Trend charts default to Jan 2015 – Sep 2017 (page filter).
- [ ] Slicers behave across pages 1–4; Reset works.
- [ ] No visual shows "profit" or "margin": use "Benefit".
- [ ] Fonts and colours match the theme on all pages.

## Step 9: Save and share
Save as `power_bi/LOGISTICS_360.pbix`. Take one screenshot per page (View > Fit to page) into `power_bi/screenshots/`. If the file is over 100 MB, do not push it to GitHub; link to it or use Git LFS. Send me the screenshots and I will review spacing, labels and numbers.
