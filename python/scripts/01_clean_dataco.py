"""
LOGISTICS 360 - Phase 2: Data cleaning
Run from the LOGISTICS_360 folder:   python python/scripts/01_clean_dataco.py
Reads  : dataset/raw/DataCoSupplyChainDataset.csv   (never modified)
Writes : dataset/cleaned/logistics360_clean.csv
         documentation/cleaning_log.json
Dependencies: pandas, numpy
"""
import json
from pathlib import Path
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
RAW = ROOT / "dataset/raw/DataCoSupplyChainDataset.csv"
OUT = ROOT / "dataset/cleaned/logistics360_clean.csv"
LOG = ROOT / "documentation/cleaning_log.json"
OUT.parent.mkdir(parents=True, exist_ok=True)
LOG.parent.mkdir(parents=True, exist_ok=True)

# Spanish -> English country names (only values that differ; verified against the 164 raw values)
COUNTRY_EN = {
 'Afganistán':'Afghanistan','Alemania':'Germany','Arabia Saudí':'Saudi Arabia','Argelia':'Algeria',
 'Azerbaiyán':'Azerbaijan','Bangladés':'Bangladesh','Baréin':'Bahrain','Belice':'Belize','Benín':'Benin',
 'Bielorrusia':'Belarus','Bosnia y Herzegovina':'Bosnia and Herzegovina','Botsuana':'Botswana','Brasil':'Brazil',
 'Bután':'Bhutan','Bélgica':'Belgium','Camboya':'Cambodia','Camerún':'Cameroon','Chipre':'Cyprus',
 'Corea del Sur':'South Korea','Costa de Marfil':"Côte d'Ivoire",'Croacia':'Croatia','Dinamarca':'Denmark',
 'Egipto':'Egypt','Emiratos Árabes Unidos':'United Arab Emirates','Eslovaquia':'Slovakia','Eslovenia':'Slovenia',
 'España':'Spain','Estados Unidos':'United States','Etiopía':'Ethiopia','Filipinas':'Philippines','Finlandia':'Finland',
 'Francia':'France','Gabón':'Gabon','Grecia':'Greece','Guadalupe':'Guadeloupe','Guayana Francesa':'French Guiana',
 'Guinea Ecuatorial':'Equatorial Guinea','Haití':'Haiti','Hungría':'Hungary','Irak':'Iraq','Irlanda':'Ireland',
 'Irán':'Iran','Italia':'Italy','Japón':'Japan','Jordania':'Jordan','Kazajistán':'Kazakhstan','Kenia':'Kenya',
 'Kirguistán':'Kyrgyzstan','Lesoto':'Lesotho','Libia':'Libya','Lituania':'Lithuania','Luxemburgo':'Luxembourg',
 'Líbano':'Lebanon','Macedonia':'North Macedonia','Malasia':'Malaysia','Marruecos':'Morocco','Martinica':'Martinique',
 'Moldavia':'Moldova','Myanmar (Birmania)':'Myanmar','México':'Mexico','Noruega':'Norway','Nueva Zelanda':'New Zealand',
 'Níger':'Niger','Omán':'Oman','Pakistán':'Pakistan','Panamá':'Panama','Papúa Nueva Guinea':'Papua New Guinea',
 'Países Bajos':'Netherlands','Perú':'Peru','Polonia':'Poland','Reino Unido':'United Kingdom',
 'República Centroafricana':'Central African Republic','República Checa':'Czech Republic',
 'República Democrática del Congo':'Democratic Republic of the Congo','República Dominicana':'Dominican Republic',
 'República de Gambia':'Gambia','República del Congo':'Republic of the Congo','Ruanda':'Rwanda','Rumania':'Romania',
 'Rusia':'Russia','Sierra Leona':'Sierra Leone','Singapur':'Singapore','Siria':'Syria','Suazilandia':'Eswatini',
 'SudAfrica':'South Africa','Sudán':'Sudan','Sudán del Sur':'South Sudan','Suecia':'Sweden','Suiza':'Switzerland',
 'Surinam':'Suriname','Sáhara Occidental':'Western Sahara','Tailandia':'Thailand','Taiwán':'Taiwan',
 'Tayikistán':'Tajikistan','Trinidad y Tobago':'Trinidad and Tobago','Turkmenistán':'Turkmenistan','Turquía':'Turkey',
 'Túnez':'Tunisia','Ucrania':'Ukraine','Uzbekistán':'Uzbekistan','Yibuti':'Djibouti','Zimbabue':'Zimbabwe',
}

log = {}
raw = pd.read_csv(RAW, encoding="latin-1", low_memory=False)
log["rows_raw"], log["cols_raw"] = int(len(raw)), int(raw.shape[1])
df = raw.copy()

# ---- Rule 1: strip + collapse whitespace in every text column --------------------------------
txt_cols = [c for c in df.columns if str(df[c].dtype) in ("object", "str", "string")]
changed = {}
for c in txt_cols:
    before = df[c]
    after = before.astype("string").str.strip().str.replace(r"\s+", " ", regex=True)
    n = int((before.fillna("") != after.fillna("")).sum())
    if n: changed[c] = n
    df[c] = after
log["whitespace_fixed_cells"] = changed

# ---- Rule 2: English country names ---------------------------------------------------------
df["Order Country"] = df["Order Country"].replace(COUNTRY_EN)
df["Customer Country"] = df["Customer Country"].replace({"EE. UU.": "United States"})
log["order_countries_after"] = int(df["Order Country"].nunique())
unmapped = sorted(c for c in df["Order Country"].unique() if any(ch in c for ch in "áéíóúñÁÉÍÓÚ"))
log["countries_still_accented_(should_be_empty_except_Cote_d'Ivoire)"] = unmapped

# ---- Rule 3: parse dates (m/d/Y H:M) ---------------------------------------------------------
df["Order DateTime"] = pd.to_datetime(df["order date (DateOrders)"], format="%m/%d/%Y %H:%M")
df["Ship DateTime"] = pd.to_datetime(df["shipping date (DateOrders)"], format="%m/%d/%Y %H:%M")
assert df["Order DateTime"].notna().all() and df["Ship DateTime"].notna().all()
df["Order Date"] = df["Order DateTime"].dt.normalize()
df["Ship Date"] = df["Ship DateTime"].dt.normalize()

# ---- Rule 4: round money fields to 2 dp (float noise such as 32.779999) --------------------
money = ["Sales", "Order Item Total", "Order Item Discount", "Benefit per order", "Order Item Product Price"]
for c in money: df[c] = df[c].round(2)

# ---- Rule 5: calculated columns --------------------------------------------------------------
df["Shipping Delay Days"] = df["Days for shipping (real)"] - df["Days for shipment (scheduled)"]
# Data-structure flag: from Oct-2017 every order has exactly 1 item (items per order falls 3.0 -> 1.0)
df["Full Structure Period"] = np.where(df["Order Date"] < "2017-10-01", "Jan 2015 - Sep 2017", "Oct 2017 - Jan 2018")

# ---- Rule 6: rename to analyst-friendly names, drop unneeded / sensitive columns -----------------
rename = {
 "Order Id": "Order ID", "Order Item Id": "Order Item ID", "Customer Id": "Customer ID",
 "Product Card Id": "Product ID", "Product Category Id": "Category ID", "Department Id": "Department ID",
 "Category Name": "Category", "Department Name": "Department", "Product Name": "Product",
 "Type": "Payment Type", "Late_delivery_risk": "Late Delivery Risk",
 "Days for shipping (real)": "Shipping Days Actual", "Days for shipment (scheduled)": "Shipping Days Scheduled",
 "Benefit per order": "Benefit", "Sales": "Gross Sales", "Order Item Total": "Net Sales",
 "Order Item Discount": "Discount Amount", "Order Item Discount Rate": "Discount Rate",
 "Order Item Product Price": "Unit Price", "Order Item Quantity": "Quantity",
 "Order Item Profit Ratio": "Benefit Ratio", "Order Region": "Region", "Order Country": "Country",
 "Order State": "Order State", "Order City": "Order City", "Order Status": "Order Status",
 "Customer Segment": "Customer Segment", "Customer Country": "Customer Country",
 "Customer City": "Customer City", "Customer State": "Customer State",
 "Latitude": "Store Latitude", "Longitude": "Store Longitude",
}
drop = {
 # privacy
 "Customer Email": "privacy (masked constant)", "Customer Password": "privacy (masked constant)",
 "Customer Fname": "privacy (personal name)", "Customer Lname": "privacy (personal name)",
 "Customer Street": "privacy (address)", "Customer Zipcode": "privacy (address)",
 # empty / constant
 "Product Description": "100% null", "Product Status": "single constant value (0)",
 "Order Zipcode": "86% null", "Product Image": "URL, no analytical value",
 # duplicates of other columns (verified identical)
 "Sales per customer": "exact copy of Order Item Total", "Order Profit Per Order": "exact copy of Benefit per order",
 "Category Id": "identical to Product Category Id", "Order Customer Id": "identical to Customer Id",
 "Order Item Cardprod Id": "identical to Product Card Id", "Product Price": "identical to Order Item Product Price",
 # replaced by parsed versions
 "order date (DateOrders)": "replaced by Order Date", "shipping date (DateOrders)": "replaced by Ship Date",
}
# verify the "identical" claims before dropping
assert (raw["Sales per customer"] == raw["Order Item Total"]).all()
assert (raw["Benefit per order"] == raw["Order Profit Per Order"]).all()
assert (raw["Category Id"] == raw["Product Category Id"]).all()
assert (raw["Order Customer Id"] == raw["Customer Id"]).all()
assert (raw["Order Item Cardprod Id"] == raw["Product Card Id"]).all()
assert np.isclose(raw["Product Price"], raw["Order Item Product Price"]).all()
df = df.drop(columns=list(drop)).rename(columns=rename)
log["columns_dropped"] = drop

# ---- Rule 7: flag (do not delete) oddities --------------------------------------------------------
df["Customer State Invalid"] = ~df["Customer State"].str.fullmatch(r"[A-Z]{2}")   # zip codes found in state field
log["customer_state_invalid_rows"] = int(df["Customer State Invalid"].sum())
log["negative_benefit_rows_kept"] = int((df["Benefit"] < 0).sum())

# ---- Column order --------------------------------------------------------------------------------
first = ["Order ID", "Order Item ID", "Order Date", "Ship Date", "Order DateTime", "Ship DateTime",
         "Customer ID", "Customer Segment", "Product ID", "Product", "Category ID", "Category",
         "Department ID", "Department", "Market", "Region", "Country", "Order State", "Order City",
         "Shipping Mode", "Payment Type", "Order Status", "Delivery Status",
         "Shipping Days Scheduled", "Shipping Days Actual", "Shipping Delay Days", "Late Delivery Risk",
         "Unit Price", "Quantity", "Gross Sales", "Discount Amount", "Discount Rate", "Net Sales",
         "Benefit", "Benefit Ratio", "Full Structure Period"]
df = df[first + [c for c in df.columns if c not in first]]

# ---- Validation vs raw -------------------------------------------------------------------------------
v = {
 "rows_before": int(len(raw)), "rows_after": int(len(df)),
 "distinct_orders_before": int(raw["Order Id"].nunique()), "distinct_orders_after": int(df["Order ID"].nunique()),
 "distinct_customers_before": int(raw["Customer Id"].nunique()), "distinct_customers_after": int(df["Customer ID"].nunique()),
 "gross_sales_before": round(float(raw["Sales"].sum()), 2), "gross_sales_after": round(float(df["Gross Sales"].sum()), 2),
 "net_sales_before": round(float(raw["Order Item Total"].sum()), 2), "net_sales_after": round(float(df["Net Sales"].sum()), 2),
 "benefit_before": round(float(raw["Benefit per order"].sum()), 2), "benefit_after": round(float(df["Benefit"].sum()), 2),
 "late_risk_items_before": int(raw["Late_delivery_risk"].sum()), "late_risk_items_after": int(df["Late Delivery Risk"].sum()),
 "order_date_min": str(df["Order Date"].min().date()), "order_date_max": str(df["Order Date"].max().date()),
 "nulls_remaining": {c: int(n) for c, n in df.isna().sum().items() if n},
 "duplicate_order_item_ids": int(df["Order Item ID"].duplicated().sum()),
}
v["late_risk_orders_distinct"] = int(df.loc[df["Late Delivery Risk"] == 1, "Order ID"].nunique())
v["late_risk_pct_orders"] = round(v["late_risk_orders_distinct"] / v["distinct_orders_after"] * 100, 2)
v["late_risk_pct_items"] = round(df["Late Delivery Risk"].mean() * 100, 2)
log["validation"] = v
assert v["rows_before"] == v["rows_after"] and v["distinct_orders_before"] == v["distinct_orders_after"]
assert abs(v["net_sales_before"] - v["net_sales_after"]) < 50          # only 2-dp rounding differences allowed
assert abs(v["gross_sales_before"] - v["gross_sales_after"]) < 50

df.to_csv(OUT, index=False, encoding="utf-8-sig", date_format="%Y-%m-%d %H:%M:%S")
log["columns_after"] = df.columns.tolist()
LOG.write_text(json.dumps(log, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
print(json.dumps(log["validation"], indent=2))
print("Columns kept:", df.shape[1], "| written:", OUT)
