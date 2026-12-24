"""Phase 5b: export pre-aggregated data for the static web dashboard.  Run from project root. Output: web/data/dashboard.json"""
import json, pandas as pd, numpy as np
from pathlib import Path
R = Path(__file__).resolve().parents[2]
d = pd.read_csv(R/"dataset/cleaned/logistics360_clean.csv", encoding="utf-8-sig", parse_dates=["Order Date"])
lab = pd.read_csv(R/"dataset/model/DimProduct.csv", encoding="utf-8-sig").drop_duplicates("Category ID").set_index("Category ID")["Category Label"]
d["Cat"] = d["Category ID"].map(lab); d["Y"] = d["Order Date"].dt.year; d["M"] = d["Order Date"].dt.strftime("%Y-%m")
freq = d.groupby("Customer ID")["Order ID"].nunique()
FREQ = [[b, int(n)] for b, n in pd.cut(freq, [0,1,3,5,10,99], labels=["1 order","2-3 orders","4-5 orders","6-10 orders","11+ orders"]).value_counts().sort_index().items()]
r2 = lambda v, n=4: round(float(v), n)
def top(s, n=8, asc=False): s = s.sort_values(ascending=asc).head(n); return [[str(k), r2(v, 2)] for k, v in s.items()]
def build(x, trim):
    o = x.groupby("Order ID").agg(late=("Late Delivery Risk","max"), ship=("Shipping Days Actual","max"), sch=("Shipping Days Scheduled","max"), dl=("Shipping Delay Days","max"),
                                  mode=("Shipping Mode","first"), st=("Order Status","first"), mk=("Market","first"), rg=("Region","first"))
    n = len(o); late = int(o.late.sum()); cust = x["Customer ID"].nunique(); sales = x["Net Sales"].sum()
    mk = x.groupby("Market")["Net Sales"].sum(); rg = x.groupby("Region")["Net Sales"].sum()
    k = dict(orders=n, sales=r2(sales,2), qty=int(x.Quantity.sum()), benefit=r2(x.Benefit.sum(),2), aov=r2(sales/n,2), disc=r2(x["Discount Rate"].mean()), prods=int(x["Product ID"].nunique()),
             cust=cust, late=late, latep=r2(late/n), ship=r2(o.ship.mean()), sch=r2(o.sch.mean()), dl=r2(o.dl.mean()), opc=r2(n/cust), topm=mk.idxmax(), topr=rg.idxmax())
    xm = x[x["Order Date"] <= "2017-09-30"] if trim else x
    mo = xm.groupby("M"); om = xm.groupby(["M","Order ID"]).agg(late=("Late Delivery Risk","max"), ship=("Shipping Days Actual","max"), sch=("Shipping Days Scheduled","max"), dl=("Shipping Delay Days","max")).groupby("M")
    months = sorted(xm.M.unique())
    S = dict(sales=[r2(mo["Net Sales"].sum()[m],0) for m in months], orders=[int(mo["Order ID"].nunique()[m]) for m in months], qty=[int(mo.Quantity.sum()[m]) for m in months],
             benefit=[r2(mo.Benefit.sum()[m],0) for m in months], disc=[r2(mo["Discount Rate"].mean()[m]) for m in months], cust=[int(mo["Customer ID"].nunique()[m]) for m in months],
             late=[r2(om.late.mean()[m]) for m in months], ship=[r2(om.ship.mean()[m]) for m in months], sch=[r2(om.sch.mean()[m]) for m in months], dl=[r2(om.dl.mean()[m]) for m in months])
    lm = o.groupby("mode").late.agg(["mean","size"]); lr = o.groupby("rg").late.agg(["mean","size"])
    ps = x.groupby("Product")["Net Sales"].sum()
    return dict(k=k, months=months, S=S, trend=[[m, v] for m, v in zip(months, S["sales"])],
        donut=[["Late-risk", late], ["Not late-risk", n-late]], status=top(o.groupby("st").size(), 9), mkt=top(mk, 5), mkto=top(o.groupby("mk").size(), 5),
        reg=top(rg, 8), ctry=top(x.groupby("Country")["Net Sales"].sum(), 10), cat=top(x.groupby("Cat")["Net Sales"].sum(), 8), dept=top(x.groupby("Department")["Net Sales"].sum(), 8),
        ptop=top(ps, 10), pbot=top(ps, 10, True), seg=top(x.groupby("Customer Segment")["Net Sales"].sum(), 3),
        discb=[[f"{int(r*100)}% discount", r2(v,2)] for r, v in x.groupby("Discount Rate")["Benefit"].mean().items() if abs(r*100-round(r*100))<1e-6][:20],
        modelate=[[m, r2(v)] for m, v in lm["mean"].sort_values(ascending=False).items()], modeo=top(o.groupby("mode").size(), 4),
        reglate=[[r, r2(v)] for r, v in lr[lr["size"] >= 50]["mean"].sort_values(ascending=False).head(8).items()],
        shipdist=[[f"{int(k)} days", int(v)] for k, v in o.ship.value_counts().sort_index().items()], freq=FREQ)
MARKETS = sorted(d.Market.unique()); MODES = sorted(d["Shipping Mode"].unique()); YEARS = ["All", "2015", "2016", "2017", "2018"]
out = {"_meta": {"markets": MARKETS, "modes": MODES, "years": YEARS}}
for y in YEARS:
    dy = d if y == "All" else d[d.Y == int(y)]
    for m in ["All"] + MARKETS:
        dm = dy if m == "All" else dy[dy.Market == m]
        for sm in ["All"] + MODES:
            x = dm if sm == "All" else dm[dm["Shipping Mode"] == sm]
            if len(x) == 0 or (y == "All" and (x["Order Date"] <= "2017-09-30").sum() == 0): continue
            out[f"{y}|{m}|{sm}"] = build(x, y == "All")
(R/"web/data/dashboard.json").write_text(json.dumps(out, separators=(",", ":")))
a = out["All|All|All"]["k"]; print("combos:", len(out)-1, "| All orders", a["orders"], a["sales"], a["latep"]); print(len(json.dumps(out, separators=(",", ":")))//1024, "KB")
