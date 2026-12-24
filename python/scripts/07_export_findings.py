"""Phase 5c: compute the 'Key findings' shown on the Insights page. Every number comes from the cleaned data / model results.
Run from project root after 06: python python/scripts/07_export_findings.py   -> web/data/findings.json"""
import json, pandas as pd
from pathlib import Path
R = Path(__file__).resolve().parents[2]
d = pd.read_csv(R/"dataset/cleaned/logistics360_clean.csv", encoding="utf-8-sig")
m = json.load(open(R/"documentation/model_results.json"))
o = d.groupby("Order ID").agg(late=("Late Delivery Risk", "max"), mode=("Shipping Mode", "first"), sch=("Shipping Days Scheduled", "max"))
pc = lambda v, n=0: f"{v*100:.{n}f}%"
fc = o[o["mode"] == "First Class"]
neg = (d.Benefit < 0).mean()
bd = d.groupby("Discount Rate").Benefit.mean(); lo_r, hi_r = bd.index.min(), bd.index.max()
mk = d.groupby("Market")["Net Sales"].sum().sort_values(ascending=False)
cf = d.groupby("Customer ID")["Order ID"].nunique(); one = (cf == 1).mean()
f = m["finding"]; gain = m["metrics"][m["best"]]["roc_auc"] - m["metrics"]["Shipping-mode rule (baseline)"]["roc_auc"]
F = [
 {"big": pc(o.late.mean()), "title": "of all orders are flagged late", "text": "More than half of orders shipped slower than their scheduled window. That is the baseline everything else is measured against.", "page": 2},
 {"big": pc(fc.late.mean()), "title": "of First Class orders run late", "text": f"First Class promises shipping in {int(fc.sch.max())} day. With a window that tight, almost every order is flagged late.", "page": 2},
 {"big": f"{pc(f['same_day_before_noon_late'])} vs {pc(f['same_day_from_noon_late'])}", "title": "Same Day: before vs after noon", "text": "Same Day orders placed before 12:00 are never flagged late; from 12:00 almost all are. It looks like a noon cut-off rule in the data.", "page": 4},
 {"big": pc(neg, 1), "title": "of items earn a negative benefit", "text": "About 1 in 5 items has a negative benefit. The data has no cost figures, so benefit is only an estimate of profit.", "page": 1},
 {"big": f"{bd[lo_r]:.0f} to {bd[hi_r]:.0f}", "title": "benefit per item as discounts rise", "text": f"Average benefit per item falls from {bd[lo_r]:.2f} at {pc(lo_r)} discount to {bd[hi_r]:.2f} at {pc(hi_r)}. That is an association, not proof that discounts cause it.", "page": 1},
 {"big": pc(mk.iloc[0]/mk.sum(), 0), "title": f"of sales come from {mk.index[0]}", "text": f"{mk.index[0]} is the biggest market, ahead of {mk.index[1]} ({pc(mk.iloc[1]/mk.sum())}).", "page": 3},
 {"big": pc(one), "title": "of customers ordered only once", "text": f"Most customers come back: the average is {len(set(d['Order ID']))/len(cf):.1f} orders per customer, but a large group never repeats.", "page": 3},
 {"big": f"+{gain:.2f} AUC", "title": "what the model adds", "text": "The prediction model beats a rule that only knows the shipping method by a small margin. Shipping method does most of the work.", "page": 4},
]
(R/"web/data/findings.json").write_text(json.dumps(F, ensure_ascii=False, separators=(",", ":")))
for x in F: print(x["big"], "|", x["title"])
