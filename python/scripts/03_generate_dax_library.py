"""
LOGISTICS 360 - Phase 4: DAX measure library + expected values for validation
Run from project root:  python python/scripts/03_generate_dax_library.py
Needs: dataset/model/*.csv (from 02_build_star_schema.py)
Writes: documentation/dax_measures.md, power_bi/dax/measures.dax, documentation/dax_expected_values.csv
"""
from pathlib import Path
import numpy as np, pandas as pd

ROOT = Path(__file__).resolve().parents[2]; M = ROOT / "dataset/model/"
f = pd.read_csv(M / "FactOrderItems.csv", encoding="utf-8-sig")
geo = pd.read_csv(M / "DimGeography.csv", encoding="utf-8-sig"); shp = pd.read_csv(M / "DimShipping.csv", encoding="utf-8-sig")
sta = pd.read_csv(M / "DimStatus.csv", encoding="utf-8-sig"); pay = pd.read_csv(M / "DimPayment.csv", encoding="utf-8-sig")
prd = pd.read_csv(M / "DimProduct.csv", encoding="utf-8-sig"); dte = pd.read_csv(M / "DimDate.csv", encoding="utf-8-sig", parse_dates=["Date"])
j = (f.merge(geo, on="Geography Key").merge(shp, on="Shipping Key").merge(pay, on="Payment Key").merge(sta, on="Status Key")
      .merge(prd[["Product ID", "Product", "Category Label", "Department"]], on="Product ID")
      .merge(dte[["Date Key", "Year", "Month Number", "Year-Month"]].rename(columns={"Date Key": "Order Date Key"}), on="Order Date Key"))
assert len(j) == len(f)

def kpis(x):
    o = x.groupby("Order ID")
    r = {}
    r["Total Orders"] = x["Order ID"].nunique(); r["Total Order Items"] = len(x)
    r["Gross Sales"] = x["Gross Sales"].sum(); r["Net Sales"] = x["Net Sales"].sum(); r["Total Discount"] = x["Discount Amount"].sum()
    r["Total Quantity"] = x["Quantity"].sum(); r["Total Benefit"] = x["Benefit"].sum()
    r["Unique Customers"] = x["Customer ID"].nunique(); r["Number of Products"] = x["Product ID"].nunique()
    r["Average Order Value"] = r["Net Sales"] / r["Total Orders"]; r["Avg Items per Order"] = r["Total Order Items"] / r["Total Orders"]
    r["Avg Discount Rate"] = x["Discount Rate"].mean(); r["Discount % of Gross Sales"] = r["Total Discount"] / r["Gross Sales"]
    r["Benefit per Order"] = r["Total Benefit"] / r["Total Orders"]; r["Benefit to Net Sales Ratio"] = r["Total Benefit"] / r["Net Sales"]
    r["Loss-Making Items"] = int((x["Benefit"] < 0).sum()); r["Loss-Making Item %"] = r["Loss-Making Items"] / len(x)
    late = x.loc[x["Late Delivery Risk"] == 1, "Order ID"].nunique()
    r["Late Risk Orders"] = late; r["Late Risk %"] = late / r["Total Orders"]; r["Not Late-Risk Orders"] = r["Total Orders"] - late
    elig = x.loc[x["Delivery Status"] != "Shipping canceled", "Order ID"].nunique()
    r["Late Risk % (excl. Canceled Shipping)"] = late / elig
    r["Avg Shipping Days (Actual)"] = o["Shipping Days Actual"].max().mean(); r["Avg Scheduled Days"] = o["Shipping Days Scheduled"].max().mean()
    r["Avg Delay Days"] = o["Shipping Delay Days"].max().mean()
    r["Avg Orders per Customer"] = r["Total Orders"] / r["Unique Customers"]
    return r

contexts = {"No filter": j, "Market = LATAM": j[j.Market == "LATAM"], "Order Year = 2016": j[j.Year == 2016],
            "Shipping Mode = First Class": j[j["Shipping Mode"] == "First Class"],
            "Market = Europe AND Order Year = 2017": j[(j.Market == "Europe") & (j.Year == 2017)]}
exp = {k: kpis(v) for k, v in contexts.items()}
A = exp["No filter"]
rows = [{"Context": c, "Measure": m, "Expected": v} for c, d in exp.items() for m, v in d.items()]

# time intelligence / ranking / ship-date expectations
ns = j.groupby("Year-Month")["Net Sales"].sum(); nsy = j.groupby("Year")["Net Sales"].sum()
T = {"dec16": ns["2016-12"], "nov16": ns["2016-11"], "jan15": ns["2015-01"], "y15": nsy[2015], "y16": nsy[2016], "y17": nsy[2017]}
T["mom"] = T["dec16"] / T["nov16"] - 1; T["yoy16"] = T["y16"] / T["y15"] - 1
mk = j.groupby("Market")["Net Sales"].sum().sort_values(ascending=False); rg = j.groupby("Region")["Net Sales"].sum().sort_values(ascending=False)
ct = j.groupby("Country")["Net Sales"].sum().sort_values(ascending=False); pr = j.groupby("Product")["Net Sales"].sum().sort_values(ascending=False)
shipped2018 = f.loc[f["Ship Date Key"] // 10000 == 2018, "Order ID"].nunique()
cust_orders = f.groupby("Customer ID")["Order ID"].nunique()
bands = pd.cut(cust_orders, [0, 1, 3, 5, 10, 999], labels=["1 order", "2-3 orders", "4-5 orders", "6-10 orders", "11+ orders"]).value_counts().sort_index()
rows += [{"Context": "Time/Rank", "Measure": k, "Expected": v} for k, v in {
    "Net Sales Dec 2016": T["dec16"], "Net Sales Nov 2016 (=Previous Month for Dec 2016)": T["nov16"], "MoM Growth Dec 2016": T["mom"],
    "Net Sales 2015": T["y15"], "Net Sales 2016": T["y16"], "YoY Growth 2016": T["yoy16"], "Net Sales Previous Month for Jan 2015": "BLANK",
    "Top Market": mk.index[0], "Top Market Net Sales": mk.iloc[0], "Top Region": rg.index[0], "Top Region Sales": rg.iloc[0],
    "Top Country": ct.index[0], "Top Product": pr.index[0], "Top Product Sales": pr.iloc[0], "Orders Shipped in 2018 (ship-date relationship)": shipped2018,
    **{f"Customers in band '{b}'": int(n) for b, n in bands.items()}}.items()]
pd.DataFrame(rows).to_csv(ROOT / "documentation/dax_expected_values.csv", index=False)

n0 = lambda v: f"{v:,.0f}"; n2 = lambda v: f"{v:,.2f}"; pc = lambda v: f"{v*100:.2f}%"
def ex(name, fmt, ctx="No filter"): return fmt(exp[ctx][name])
def ex2(name, fmt, c1="Market = LATAM", c2="Order Year = 2016"): return f"{c1}: {fmt(exp[c1][name])}; {c2}: {fmt(exp[c2][name])}"

# ---------------- measure definitions ----------------
C = "FactOrderItems"
L = []  # (folder, name, kind, dax, format, meaning, validation)
def m(folder, name, dax, fmt, meaning, validate, kind="Measure"): L.append((folder, name, kind, dax.strip("\n"), fmt, meaning, validate))

F1 = "1 Core Sales"
m(F1, "Total Orders", f"Total Orders =\nDISTINCTCOUNT ( {C}[Order ID] )", "#,0", "Number of distinct orders. Each order can contain 1-5 items, so rows are NOT orders.", f"Expected {ex('Total Orders', n0)} (no filter). Must NOT equal row count 180,519. LATAM / 2016: {ex2('Total Orders', n0)}.")
m(F1, "Total Order Items", f"Total Order Items =\nCOUNTROWS ( {C} )", "#,0", "Number of order lines (items) sold.", f"Expected {ex('Total Order Items', n0)} (no filter).")
m(F1, "Gross Sales", f"Gross Sales =\nSUM ( {C}[Gross Sales] )", "#,0.00", "Unit price x quantity BEFORE discount. This is the dataset's original 'Sales' column.", f"Expected {ex('Gross Sales', n2)}.")
m(F1, "Net Sales", f"Net Sales =\nSUM ( {C}[Net Sales] )", "#,0.00", "Value after discount (original 'Order Item Total'). **This is the headline sales figure on the dashboards** because the dataset's Benefit is computed on it. Currency is not stated in the data, so no symbol is added.", f"Expected {ex('Net Sales', n2)}. LATAM / 2016: {ex2('Net Sales', n2)}.")
m(F1, "Total Discount", f"Total Discount =\nSUM ( {C}[Discount Amount] )", "#,0.00", "Money given away in discounts.", f"Expected {ex('Total Discount', n2)}. Check: Gross Sales - Net Sales is about equal (rounding aside).")
m(F1, "Total Quantity", f"Total Quantity =\nSUM ( {C}[Quantity] )", "#,0", "Units sold.", f"Expected {ex('Total Quantity', n0)}.")
m(F1, "Total Benefit", f"Total Benefit =\nSUM ( {C}[Benefit] )", "#,0.00", "Sum of the dataset's 'Benefit per order' (a profit PROXY: no cost or expense columns exist). Label it 'Benefit', never 'Profit'.", f"Expected {ex('Total Benefit', n2)}.")
m(F1, "Unique Customers", f"Unique Customers =\nDISTINCTCOUNT ( {C}[Customer ID] )", "#,0", "Customers who placed at least one order in the current selection.", f"Expected {ex('Unique Customers', n0)}. LATAM / 2016: {ex2('Unique Customers', n0)}.")
m(F1, "Number of Products", f"Number of Products =\nDISTINCTCOUNT ( {C}[Product ID] )", "#,0", "Distinct products sold in the selection (not the catalogue size).", f"Expected {ex('Number of Products', n0)}.")
m(F1, "Average Order Value", "Average Order Value =\nDIVIDE ( [Net Sales], [Total Orders] )", "#,0.00", "Average net value of one order (not one item).", f"Expected {ex('Average Order Value', n2)}. Equals Net Sales / Total Orders on any filter.")
m(F1, "Avg Items per Order", "Avg Items per Order =\nDIVIDE ( [Total Order Items], [Total Orders] )", "0.00", "Basket size. Useful context for the Oct-2017 structure change (falls from ~3.0 to ~1.0).", f"Expected {ex('Avg Items per Order', lambda v: f'{v:.2f}')}.")
m(F1, "Avg Discount Rate", f"Avg Discount Rate =\nAVERAGE ( {C}[Discount Rate] )", "0.0%", "Simple average of the item discount rate (each item counts equally).", f"Expected {ex('Avg Discount Rate', pc)}.")
m(F1, "Discount % of Gross Sales", "Discount % of Gross Sales =\nDIVIDE ( [Total Discount], [Gross Sales] )", "0.0%", "Value-weighted discount: how much of gross sales was given away. Differs from Avg Discount Rate because big-ticket items weigh more.", f"Expected {ex('Discount % of Gross Sales', pc)}.")
m(F1, "Benefit per Order", "Benefit per Order =\nDIVIDE ( [Total Benefit], [Total Orders] )", "#,0.00", "Average benefit (profit proxy) earned by one order.", f"Expected {ex('Benefit per Order', n2)}.")
m(F1, "Benefit to Net Sales Ratio", "Benefit to Net Sales Ratio =\nDIVIDE ( [Total Benefit], [Net Sales] )", "0.0%", "Benefit as a share of net sales. **Not a profit margin**: Benefit has no validated cost definition. Name it exactly this on visuals.", f"Expected {ex('Benefit to Net Sales Ratio', pc)}.")
m(F1, "Loss-Making Items", f"Loss-Making Items =\nCALCULATE ( COUNTROWS ( {C} ), {C}[Benefit] < 0 )", "#,0", "Items whose Benefit is negative. Kept in the data because there is no evidence they are errors.", f"Expected {ex('Loss-Making Items', n0)}.")
m(F1, "Loss-Making Item %", "Loss-Making Item % =\nDIVIDE ( [Loss-Making Items], [Total Order Items] )", "0.0%", "Share of items with negative benefit.", f"Expected {ex('Loss-Making Item %', pc)}.")

F2 = "2 Delivery & Risk"
m(F2, "Late Risk Orders", f"Late Risk Orders =\nCALCULATE (\n    DISTINCTCOUNT ( {C}[Order ID] ),\n    {C}[Late Delivery Risk] = 1\n)", "#,0", "Orders flagged late: actual shipping days exceeded scheduled days (a flag computed after shipping, not verified customer delivery). The flag is identical for every item of an order (verified), so counting distinct orders is safe.", f"Expected {ex('Late Risk Orders', n0)}. First Class: {ex('Late Risk Orders', n0, 'Shipping Mode = First Class')}.")
m(F2, "Late Risk %", "Late Risk % =\nDIVIDE ( [Late Risk Orders], [Total Orders] )", "0.0%", "Share of orders flagged late-risk. Canceled shipments count as NOT late in the source data.", f"Expected {ex('Late Risk %', pc)}. First Class: {ex('Late Risk %', pc, 'Shipping Mode = First Class')}; LATAM: {ex('Late Risk %', pc, 'Market = LATAM')}.")
m(F2, "Not Late-Risk Orders", "Not Late-Risk Orders =\n[Total Orders] - [Late Risk Orders]", "#,0", "Complement of Late Risk Orders: on-time, ahead of schedule, or canceled shipping. Used for the donut.", f"Expected {ex('Not Late-Risk Orders', n0)}; Late + Not Late must equal Total Orders on every filter.")
m(F2, "Late Risk % (excl. Canceled Shipping)", f"Late Risk % (excl. Canceled Shipping) =\nVAR _eligible =\n    CALCULATE ( [Total Orders], DimStatus[Delivery Status] <> \"Shipping canceled\" )\nRETURN\n    DIVIDE ( [Late Risk Orders], _eligible )", "0.0%", "Late share among orders whose shipping was not canceled: a fairer view because canceled shipments can never be flagged late.", f"Expected {ex('Late Risk % (excl. Canceled Shipping)', pc)}. Must be >= Late Risk %.")
m(F2, "Avg Shipping Days (Actual)", f"Avg Shipping Days (Actual) =\nAVERAGEX (\n    VALUES ( {C}[Order ID] ),\n    CALCULATE ( MAX ( {C}[Shipping Days Actual] ) )\n)", "0.00", "Average actual shipping days PER ORDER (shipping days repeat on every item, so a plain AVERAGE would over-weight big baskets). Elapsed time from order to shipment, not to customer delivery.", f"Expected {ex('Avg Shipping Days (Actual)', lambda v: f'{v:.4f}')}. First Class: {ex('Avg Shipping Days (Actual)', lambda v: f'{v:.4f}', 'Shipping Mode = First Class')}.")
m(F2, "Avg Scheduled Days", f"Avg Scheduled Days =\nAVERAGEX (\n    VALUES ( {C}[Order ID] ),\n    CALCULATE ( MAX ( {C}[Shipping Days Scheduled] ) )\n)", "0.00", "Average promised shipping window per order.", f"Expected {ex('Avg Scheduled Days', lambda v: f'{v:.4f}')}.")
m(F2, "Avg Delay Days", f"Avg Delay Days =\nAVERAGEX (\n    VALUES ( {C}[Order ID] ),\n    CALCULATE ( MAX ( {C}[Shipping Delay Days] ) )\n)", "0.00;-0.00;0.00", "Average (actual - scheduled) days per order. Positive = slower than scheduled, negative = faster.", f"Expected {ex('Avg Delay Days', lambda v: f'{v:.4f}')}. Equals Avg Shipping Days - Avg Scheduled Days.")
m(F2, "Orders Shipped", f"Orders Shipped =\nCALCULATE (\n    DISTINCTCOUNT ( {C}[Order ID] ),\n    USERELATIONSHIP ( {C}[Ship Date Key], DimDate[Date Key] )\n)", "#,0", "Orders counted by SHIP date instead of order date (uses the inactive relationship). Every order has a single ship date (verified).", f"Expected {n0(shipped2018)} for calendar year 2018 on DimDate; compare with Total Orders for 2018 (2,123), which uses order date.")

F3 = "3 Customers"
m(F3, "Avg Orders per Customer", "Avg Orders per Customer =\nDIVIDE ( [Total Orders], [Unique Customers] )", "0.00", "Average number of orders per active customer in the selection.", f"Expected {ex('Avg Orders per Customer', lambda v: f'{v:.4f}')}. LATAM / 2016: {ex2('Avg Orders per Customer', lambda v: f'{v:.3f}')}.")
m(F3, "Customer Lifetime Orders", f"Customer Lifetime Orders =\nCALCULATE ( DISTINCTCOUNT ( {C}[Order ID] ) )", "0", "Orders a customer placed across ALL data (static: does not react to slicers). Feeds the frequency bands.", "Min 1, max 15, mean 3.18 across 20,652 customers.", kind="Calculated column on DimCustomer")
m(F3, "Order Frequency Band", "Order Frequency Band =\nSWITCH (\n    TRUE (),\n    DimCustomer[Customer Lifetime Orders] = 1, \"1 order\",\n    DimCustomer[Customer Lifetime Orders] <= 3, \"2-3 orders\",\n    DimCustomer[Customer Lifetime Orders] <= 5, \"4-5 orders\",\n    DimCustomer[Customer Lifetime Orders] <= 10, \"6-10 orders\",\n    \"11+ orders\"\n)", "Text", "Groups customers by how often they buy. Use it as the axis of the 'Customer order frequency' chart with Unique Customers as the value.", "Expected customers per band: " + ", ".join(f"{b}: {n0(n)}" for b, n in bands.items()) + " (sum 20,652).", kind="Calculated column on DimCustomer")
m(F3, "Order Frequency Band Sort", "Order Frequency Band Sort =\nSWITCH (\n    TRUE (),\n    DimCustomer[Customer Lifetime Orders] = 1, 1,\n    DimCustomer[Customer Lifetime Orders] <= 3, 2,\n    DimCustomer[Customer Lifetime Orders] <= 5, 3,\n    DimCustomer[Customer Lifetime Orders] <= 10, 4,\n    5\n)", "0", "Sort key: set 'Sort by column' of Order Frequency Band to this.", "Bands appear in order 1, 2-3, 4-5, 6-10, 11+.", kind="Calculated column on DimCustomer")

F4 = "4 Time Intelligence"
m(F4, "Net Sales Previous Month", "Net Sales Previous Month =\nCALCULATE ( [Net Sales], DATEADD ( DimDate[Date], -1, MONTH ) )", "#,0.00", "Net sales of the month before the one in context. Works because DimDate is a complete, marked date table.", f"Net Sales Previous Month in Dec 2016 = {n2(T['nov16'])}; in Jan 2015 = BLANK (no Dec 2014 data).")
m(F4, "Net Sales MoM Growth %", "Net Sales MoM Growth % =\nVAR _prev = [Net Sales Previous Month]\nRETURN\n    DIVIDE ( [Net Sales] - _prev, _prev )", "+0.0%;-0.0%;0.0%", "Month-over-month change in net sales. Blank when there is no previous month.", f"Dec 2016 = {pc(T['mom'])} ({n2(T['dec16'])} vs {n2(T['nov16'])}).")
m(F4, "Net Sales Previous Year", "Net Sales Previous Year =\nCALCULATE ( [Net Sales], SAMEPERIODLASTYEAR ( DimDate[Date] ) )", "#,0.00", "Net sales for the same period one year earlier.", f"Year 2016 -> Net Sales Previous Year = {n2(T['y15'])}; Year 2015 -> BLANK.")
m(F4, "Net Sales YoY Growth %", "Net Sales YoY Growth % =\nVAR _prev = [Net Sales Previous Year]\nRETURN\n    DIVIDE ( [Net Sales] - _prev, _prev )", "+0.0%;-0.0%;0.0%", "Year-over-year change. Valid for 2016 vs 2015 (both full years). 2017 and Jan 2018 are affected by the structure change (see Data Structure Note).", f"Year 2016 = {pc(T['yoy16'])} ({n2(T['y16'])} vs {n2(T['y15'])}); Year 2015 = BLANK. Do not interpret 2017 as a business decline.")
m(F4, "Data Structure Note", f"Data Structure Note =\nIF (\n    MAX ( {C}[Order Date Key] ) > 20170930,\n    \"Note: from Oct 2017 the source data holds single-item orders only, so sales totals are not comparable with earlier months.\",\n    BLANK ()\n)", "Text", "Warning text for a subtitle/text box. Shows only when the selected data includes orders after 30 Sep 2017 (judges data actually present, not the slicer range).", "No filter -> shows the note. Filter Trend Window = 'Jan 2015 - Sep 2017' -> BLANK.")

F5 = "5 Contribution & Ranking"
m(F5, "Net Sales Contribution %", "Net Sales Contribution % =\nDIVIDE ( [Net Sales], CALCULATE ( [Net Sales], ALLSELECTED () ) )", "0.0%", "Share of net sales within what the user has selected with slicers/filters (ALLSELECTED keeps slicers, ignores the visual's own axis).", f"Market bars must add to 100%. Top market {mk.index[0]}: {pc(mk.iloc[0]/mk.sum())}.")
m(F5, "Orders Contribution %", "Orders Contribution % =\nDIVIDE ( [Total Orders], CALCULATE ( [Total Orders], ALLSELECTED () ) )", "0.0%", "Share of orders within the current selection. Adds to 100% across markets or regions (an order has one market). **Do not use across categories/products**: an order can contain several.", f"By Market the bars sum to 100%. LATAM = {pc(exp['Market = LATAM']['Total Orders']/A['Total Orders'])}.")
m(F5, "Top Market", "Top Market =\nCONCATENATEX (\n    TOPN ( 1, ALLSELECTED ( DimGeography[Market] ), [Net Sales], DESC ),\n    DimGeography[Market], \", \"\n)", "Text", "Name of the market with the highest net sales in the selection (page 4 card).", f"Expected '{mk.index[0]}' ({n2(mk.iloc[0])}).")
m(F5, "Top Region", "Top Region =\nCONCATENATEX (\n    TOPN ( 1, ALLSELECTED ( DimGeography[Region] ), [Net Sales], DESC ),\n    DimGeography[Region], \", \"\n)", "Text", "Region with the highest net sales.", f"Expected '{rg.index[0]}'.")
m(F5, "Top Country", "Top Country =\nCONCATENATEX (\n    TOPN ( 1, ALLSELECTED ( DimGeography[Country] ), [Net Sales], DESC ),\n    DimGeography[Country], \", \"\n)", "Text", "Country with the highest net sales.", f"Expected '{ct.index[0]}'.")
m(F5, "Top Product", "Top Product =\nCONCATENATEX (\n    TOPN ( 1, ALLSELECTED ( DimProduct[Product] ), [Net Sales], DESC ),\n    DimProduct[Product], \", \"\n)", "Text", "Best-selling product by net sales.", f"Expected '{pr.index[0]}'.")
m(F5, "Top Product Sales", "Top Product Sales =\nMAXX ( ALLSELECTED ( DimProduct[Product] ), [Net Sales] )", "#,0.00", "Net sales of the best product in the selection.", f"Expected {n2(pr.iloc[0])}.")
m(F5, "Top Region Sales", "Top Region Sales =\nMAXX ( ALLSELECTED ( DimGeography[Region] ), [Net Sales] )", "#,0.00", "Net sales of the best region.", f"Expected {n2(rg.iloc[0])}.")
m(F5, "Product Sales Rank", "Product Sales Rank =\nRANKX ( ALLSELECTED ( DimProduct[Product] ), [Net Sales], , DESC, DENSE )", "0", "Rank 1 = best product. For 'Top 10' and 'Bottom 10' visuals use the visual's Top N filter on Net Sales (Top 10 / Bottom 10) instead of rank measures.", f"Rank 1 must be '{pr.index[0]}'.")

# ---------------- write outputs ----------------
(ROOT / "power_bi/dax").mkdir(parents=True, exist_ok=True)
dax_txt = ["// LOGISTICS 360 - DAX library. Paste each measure into Modeling > New measure while the '_Measures' table is selected.",
           "// Calculated columns belong on DimCustomer (Table tools > New column)."]
doc = ["# LOGISTICS 360 — Phase 4: DAX Measure Library", "",
       "Files: `power_bi/dax/measures.dax` (copy-paste) · `documentation/dax_expected_values.csv` (reference numbers) · generator `python/scripts/03_generate_dax_library.py`", "",
       "> **Status:** expected values below were computed from the model tables in pandas. The DAX itself has **not been run in Power BI Desktop** — use the 'Validate' line of each measure to confirm it on your machine. Report any mismatch and I will fix the measure.", "",
       "## Setup", "1. **Home > Enter data** → create a table named `_Measures` with one column, load it, then hide that column. (A dedicated measures table keeps the field list clean.)",
       "2. Select `_Measures`, then **Modeling > New measure** for each measure below, and set the **Format** shown (Measure tools > Format).",
       "3. For every numeric column in `FactOrderItems`, set **Summarization = Don't summarize** and hide it (update to Phase 3 step 5), so report builders can't create implicit, unvalidated measures.",
       "4. Create the three calculated columns on **DimCustomer**; set `Order Frequency Band` to *sort by* `Order Frequency Band Sort`.",
       "5. Display folders: set each measure's *Display folder* to the group heading used below.", "",
       "## Design decisions", "- **Headline sales = Net Sales** (after discount), because the dataset's Benefit and Benefit Ratio are calculated on it. Gross Sales is kept as a separate measure. Cards read *Net Sales*.",
       "- **Orders** are always `DISTINCTCOUNT([Order ID])`. **Order-level facts** (late flag, shipping days) are evaluated per order so large baskets are not over-weighted.",
       "- **Benefit** is a profit proxy: never called profit or margin.", "- No currency symbol: the dataset does not state its currency.",
       "- Nothing here uses `Late Delivery Risk` as a prediction; it is the after-shipment flag (actual days > scheduled days).", "- Predictive measures (page 5) are added in Phase 9 when the prediction table exists.", ""]
cur = None
for folder, name, kind, dax, fmt, meaning, val in L:
    if folder != cur:
        cur = folder; doc += [f"## {folder}", ""]; dax_txt += ["", f"// ===== {folder} ====="]
    doc += [f"### {name}", f"*{kind}* · Format: `{fmt}`", "", "```dax", dax, "```", f"- **Meaning:** {meaning}", f"- **Validate:** {val}", ""]
    dax_txt += ["", dax]
doc += ["## Cross-measure integrity tests (run these once)",
        "| Test | Expected |", "|---|---|",
        "| Late Risk Orders + Not Late-Risk Orders = Total Orders | true under every slicer combination |",
        "| Gross Sales − Total Discount ≈ Net Sales | within ~0.1% (cent rounding) |",
        "| Sum of Net Sales by Market = card Net Sales | 33,054,402.04 |",
        "| Sum of Orders by Market = Total Orders card | 65,752 (an order has one market) |",
        "| Sum of Orders by Category ≠ Total Orders card | expected; the card shows 65,752 (an order may span categories) |",
        "| Avg Shipping Days − Avg Scheduled Days = Avg Delay Days | true |",
        "| Empty selection (e.g. a slicer combination with no data) | ratios show BLANK, never an error or 0/0 |",
        "| Page filter Trend Window = 'Jan 2015 - Sep 2017' | Data Structure Note is blank |", "",
        "## Reference values (no filter)", "| Measure | Expected |", "|---|---|"]
for k in ["Total Orders", "Total Order Items", "Net Sales", "Gross Sales", "Total Benefit", "Unique Customers", "Late Risk Orders"]:
    doc.append(f"| {k} | {n2(A[k]) if 'Sales' in k or 'Benefit' in k else n0(A[k])} |")
for k in ["Late Risk %", "Benefit to Net Sales Ratio", "Discount % of Gross Sales"]:
    doc.append(f"| {k} | {pc(A[k])} |")
doc.append(f"| Avg Shipping Days (Actual) | {A['Avg Shipping Days (Actual)']:.4f} |")
doc.append("\nFull table (5 filter contexts + time/rank checks): `documentation/dax_expected_values.csv`.")
(ROOT / "documentation/dax_measures.md").write_text("\n".join(doc), encoding="utf-8")
(ROOT / "power_bi/dax/measures.dax").write_text("\n".join(dax_txt), encoding="utf-8")
print(len(L), "measures/columns written")
for k in ["Total Orders","Net Sales","Gross Sales","Total Benefit","Late Risk %","Late Risk % (excl. Canceled Shipping)","Avg Shipping Days (Actual)","Avg Scheduled Days","Avg Delay Days","Benefit to Net Sales Ratio","Discount % of Gross Sales","Avg Discount Rate","Avg Orders per Customer"]: print(k, A[k])
print(mk.head(3).to_dict(), rg.index[0], ct.index[0], pr.index[0], pr.iloc[0]); print(T); print(bands.to_dict(), shipped2018)
