"""
LOGISTICS 360 - Phase 3: build + validate the star schema (reference implementation of the Power Query logic)
Run from project root:  python python/scripts/02_build_star_schema.py
Reads : dataset/cleaned/logistics360_clean.csv
Writes: dataset/model/{FactOrderItems,DimDate,DimProduct,DimCustomer,DimGeography,DimShipping,DimPayment,DimStatus}.csv
        documentation/model_validation.json
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "dataset/model"; OUT.mkdir(parents=True, exist_ok=True)
d = pd.read_csv(ROOT / "dataset/cleaned/logistics360_clean.csv", encoding="utf-8-sig", parse_dates=["Order Date", "Ship Date"])
N_ROWS, N_ORD = len(d), d["Order ID"].nunique()

def add_key(df, name, sort_cols):
    df = df.drop_duplicates().sort_values(sort_cols).reset_index(drop=True)
    df.insert(0, name, np.arange(1, len(df) + 1))
    return df

# ---------------- dimensions ----------------
dim_geo = add_key(d[["Market", "Region", "Country"]], "Geography Key", ["Market", "Region", "Country"])
dim_pay = add_key(d[["Payment Type"]], "Payment Key", ["Payment Type"])
dim_ship = d[["Shipping Mode", "Shipping Days Scheduled"]].drop_duplicates().rename(columns={"Shipping Days Scheduled": "Mode Scheduled Days"})
dim_ship = add_key(dim_ship, "Shipping Key", ["Mode Scheduled Days"])
dim_status = add_key(d[["Order Status", "Delivery Status"]], "Status Key", ["Order Status", "Delivery Status"])
dim_cust = d[["Customer ID", "Customer Segment"]].drop_duplicates().sort_values("Customer ID").reset_index(drop=True)

dim_prod = (d[["Product ID", "Product", "Category ID", "Category", "Department ID", "Department", "Unit Price"]]
            .drop_duplicates().sort_values("Product ID").reset_index(drop=True).rename(columns={"Unit Price": "List Price"}))
dup_cat = dim_prod.groupby("Category")["Category ID"].transform("nunique") > 1       # 'Electronics' = IDs 13 and 37
dim_prod["Category Label"] = np.where(dup_cat, dim_prod["Category"] + " (" + dim_prod["Department"] + ")", dim_prod["Category"])

dates = pd.DataFrame({"Date": pd.date_range("2015-01-01", "2018-12-31")})
dates.insert(0, "Date Key", dates["Date"].dt.year * 10000 + dates["Date"].dt.month * 100 + dates["Date"].dt.day)
dates["Year"] = dates["Date"].dt.year
dates["Quarter"] = "Q" + dates["Date"].dt.quarter.astype(str)
dates["Month Number"] = dates["Date"].dt.month
dates["Month Name"] = dates["Date"].dt.strftime("%b")
dates["Year-Month"] = dates["Date"].dt.strftime("%Y-%m")
dates["Year-Month Key"] = dates["Year"] * 100 + dates["Month Number"]
dates["Day of Week"] = dates["Date"].dt.strftime("%a")
dates["Day of Week Number"] = dates["Date"].dt.dayofweek + 1
dates["Trend Window"] = np.where(dates["Date"] <= "2017-09-30", "Jan 2015 - Sep 2017", "Oct 2017 onward (structure change)")
dim_date = dates

# ---------------- fact ----------------
f = d.copy()
f["Order Date Key"] = f["Order Date"].dt.year * 10000 + f["Order Date"].dt.month * 100 + f["Order Date"].dt.day
f["Ship Date Key"] = f["Ship Date"].dt.year * 10000 + f["Ship Date"].dt.month * 100 + f["Ship Date"].dt.day
f = f.merge(dim_geo, on=["Market", "Region", "Country"], how="left", validate="m:1")
f = f.merge(dim_pay, on="Payment Type", how="left", validate="m:1")
f = f.merge(dim_ship[["Shipping Key", "Shipping Mode"]], on="Shipping Mode", how="left", validate="m:1")
f = f.merge(dim_status, on=["Order Status", "Delivery Status"], how="left", validate="m:1")
fact_cols = ["Order ID", "Order Item ID", "Order Date Key", "Ship Date Key", "Customer ID", "Product ID",
             "Geography Key", "Shipping Key", "Payment Key", "Status Key",
             "Quantity", "Unit Price", "Gross Sales", "Discount Amount", "Discount Rate", "Net Sales",
             "Benefit", "Benefit Ratio", "Shipping Days Scheduled", "Shipping Days Actual",
             "Shipping Delay Days", "Late Delivery Risk"]
fact = f[fact_cols]

# ---------------- validation ----------------
v = {}
v["fact_rows"] = len(fact); v["fact_rows_equal_source"] = len(fact) == N_ROWS
v["fact_order_item_id_unique"] = bool(fact["Order Item ID"].is_unique)
v["null_keys_in_fact"] = int(fact[["Order Date Key", "Ship Date Key", "Customer ID", "Product ID", "Geography Key", "Shipping Key", "Payment Key", "Status Key"]].isna().sum().sum())
v["dim_keys_unique"] = {n: bool(t[k].is_unique) for n, t, k in [("DimDate", dim_date, "Date Key"), ("DimProduct", dim_prod, "Product ID"),
    ("DimCustomer", dim_cust, "Customer ID"), ("DimGeography", dim_geo, "Geography Key"), ("DimShipping", dim_ship, "Shipping Key"),
    ("DimPayment", dim_pay, "Payment Key"), ("DimStatus", dim_status, "Status Key")]}
v["orphans"] = {
    "order_date": int((~fact["Order Date Key"].isin(dim_date["Date Key"])).sum()),
    "ship_date": int((~fact["Ship Date Key"].isin(dim_date["Date Key"])).sum()),
    "customer": int((~fact["Customer ID"].isin(dim_cust["Customer ID"])).sum()),
    "product": int((~fact["Product ID"].isin(dim_prod["Product ID"])).sum())}
v["dim_rows"] = {"DimDate": len(dim_date), "DimProduct": len(dim_prod), "DimCustomer": len(dim_cust), "DimGeography": len(dim_geo),
                 "DimShipping": len(dim_ship), "DimPayment": len(dim_pay), "DimStatus": len(dim_status)}

# Simulate what a Power BI visual does (fact -> dimension join, then aggregate) and compare with the cleaned source
def cmp(name, model_series, src_series):
    ok = np.allclose(model_series.sort_index().values, src_series.sort_index().values, atol=0.01)
    v.setdefault("aggregation_matches_source", {})[name] = bool(ok)

j = (fact.merge(dim_geo, on="Geography Key").merge(dim_ship, on="Shipping Key").merge(dim_prod, on="Product ID")
         .merge(dim_status, on="Status Key").merge(dim_date.add_prefix("OD_"), left_on="Order Date Key", right_on="OD_Date Key")
         .merge(dim_cust, on="Customer ID"))
assert len(j) == N_ROWS, "join multiplied or dropped rows"
cmp("net_sales_by_market", j.groupby("Market")["Net Sales"].sum(), d.groupby("Market")["Net Sales"].sum())
cmp("benefit_by_department", j.groupby("Department")["Benefit"].sum(), d.groupby("Department")["Benefit"].sum())
cmp("gross_sales_by_shipmode", j.groupby("Shipping Mode")["Gross Sales"].sum(), d.groupby("Shipping Mode")["Gross Sales"].sum())
cmp("net_sales_by_order_year", j.groupby("OD_Year")["Net Sales"].sum(), d.groupby(d["Order Date"].dt.year)["Net Sales"].sum())
cmp("orders_by_market_distinct", j.groupby("Market")["Order ID"].nunique(), d.groupby("Market")["Order ID"].nunique())
cmp("orders_by_order_status_distinct", j.groupby("Order Status")["Order ID"].nunique(), d.groupby("Order Status")["Order ID"].nunique())
cmp("late_orders_by_region", j[j["Late Delivery Risk"] == 1].groupby("Region")["Order ID"].nunique(), d[d["Late Delivery Risk"] == 1].groupby("Region")["Order ID"].nunique())
v["orders_by_market_sum_equals_total"] = int(j.groupby("Market")["Order ID"].nunique().sum()) == N_ORD            # no order spans markets
v["orders_by_category_sum_vs_total"] = {"sum_of_category_distinct_orders": int(j.groupby("Category Label")["Order ID"].nunique().sum()), "true_total": int(N_ORD),
                                        "note": "Exceeds total because an order can contain several categories - expected, never add category order counts"}
v["customers_distinct"] = int(j["Customer ID"].nunique())
v["ship_date_orders_2018"] = int(fact.loc[fact["Ship Date Key"] >= 20180101, "Order ID"].nunique())
# Item-level vs order-level average shipping days (matters for the DAX in Phase 4)
order_lvl = d.groupby("Order ID")["Shipping Days Actual"].first().mean()
v["avg_ship_days_item_level"] = round(d["Shipping Days Actual"].mean(), 4)
v["avg_ship_days_order_level"] = round(order_lvl, 4)
v["all_checks_pass"] = bool(v["fact_rows_equal_source"] and v["fact_order_item_id_unique"] and v["null_keys_in_fact"] == 0
                            and all(v["dim_keys_unique"].values()) and sum(v["orphans"].values()) == 0
                            and all(v["aggregation_matches_source"].values()) and v["orders_by_market_sum_equals_total"])

for name, t in [("FactOrderItems", fact), ("DimDate", dim_date), ("DimProduct", dim_prod), ("DimCustomer", dim_cust),
                ("DimGeography", dim_geo), ("DimShipping", dim_ship), ("DimPayment", dim_pay), ("DimStatus", dim_status)]:
    t.to_csv(OUT / f"{name}.csv", index=False, encoding="utf-8-sig", date_format="%Y-%m-%d")
(ROOT / "documentation/model_validation.json").write_text(json.dumps(v, indent=2, default=str))
print(json.dumps(v, indent=2, default=str))
