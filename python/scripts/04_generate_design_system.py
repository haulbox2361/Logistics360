"""
LOGISTICS 360 - Phase 5: design system generated from the reference screenshot
Run from project root: python python/scripts/04_generate_design_system.py
Writes: power_bi/theme/LOGISTICS_360_theme.json, power_bi/theme/layout_spec.json, power_bi/theme/icons/*.svg,
        power_bi/screenshots/page_template_wireframe.png, power_bi/screenshots/reference_vs_template.png
Single source of truth for every colour and coordinate used in documentation/design_system.md
"""
import json
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Circle, Wedge, Rectangle

ROOT = Path(__file__).resolve().parents[2]
TH = ROOT / "power_bi/theme"; (TH / "icons").mkdir(parents=True, exist_ok=True)
SS = ROOT / "power_bi/screenshots"; SS.mkdir(parents=True, exist_ok=True)

# ------------------------------------------------------------------ palette (sampled from the screenshot; see confidence column)
P = dict(
    page_bg="#F6F6F6", card_bg="#E7E7E7", kpi_bg="#E1E3E8", rail_bg="#E7E7E7",
    primary="#094782", light_blue="#B4D6F9", mid_blue="#2E92F0", soft_blue="#6FB4F5",
    heading="#1D4A70", label_blue="#28516C", text_dark="#3B3B3B", text_grey="#626262",
    grey_bar="#B3B3B3", pie_grey="#C8C8C8", green="#028200", red="#EE0706",
    pill_bg="#EDF5FB", btn_bg="#F0F0F0", icon="#144878", gridline="#D0D0D0",
)

# ------------------------------------------------------------------ layout (1280 x 720 canvas)
W, H = 1280, 720
CX, CR = 108, 1252                     # content left / right edge
rail = dict(x=0, y=0, w=96, h=H)
title = dict(x=CX, y=14, w=560, h=40)
date_pill = dict(x=690, y=18, w=300, h=36)
year_tiles = [dict(x=1011 + i * 62, y=18, w=56, h=36, label=str(2015 + i)) for i in range(4)]
KPI_Y, KPI_H, KPI_W, KPI_GAP = 64, 84, 182, 10.4
kpis = [dict(x=round(CX + i * (KPI_W + KPI_GAP), 1), y=KPI_Y, w=KPI_W, h=KPI_H) for i in range(6)]
COL_W, GAP = (CR - CX - 2 * 12) / 3, 12
ROW_H, ROW1_Y = 267, 158
cols = [round(CX + i * (COL_W + GAP), 1) for i in range(3)]
rows = [ROW1_Y, ROW1_Y + ROW_H + GAP]
slots = {f"R{r+1}C{c+1}": dict(x=cols[c], y=rows[r], w=round(COL_W, 1), h=ROW_H) for r in range(2) for c in range(3)}
span2 = lambda r, c: dict(x=cols[c], y=rows[r], w=round(2 * COL_W + GAP, 1), h=ROW_H)
nav_y = [190, 268, 346, 424, 502]
nav = [dict(x=16, y=y, w=64, h=64) for y in nav_y]
rail_items = dict(filter_icon=dict(x=24, y=40, w=48, h=48), nav_buttons=nav, reset=dict(x=16, y=610, w=64, h=64))
filter_drawer = dict(x=CX, y=KPI_Y, w=250, h=640, slicer_h=34, slicer_pitch=58)
tooltip_page = dict(w=320, h=200)
layout = dict(canvas=dict(w=W, h=H), page_background=P["page_bg"], rail=rail, rail_items=rail_items, title=title, date_pill=date_pill,
              year_tiles=year_tiles, kpi_tiles=kpis, chart_slots=slots,
              wide_slots_examples=dict(R1C1_C2=span2(0, 0), R2C2_C3=span2(1, 1)), filter_drawer=filter_drawer, tooltip_page=tooltip_page,
              card_corner_radius=10, kpi_corner_radius=8, gap_between_cards=GAP)
(TH / "layout_spec.json").write_text(json.dumps(layout, indent=2))

# ------------------------------------------------------------------ Power BI theme
sol = lambda c: {"solid": {"color": c}}
theme = {
    "name": "LOGISTICS 360",
    "dataColors": [P["primary"], P["light_blue"], P["mid_blue"], P["soft_blue"], P["pie_grey"], P["green"], P["red"], P["heading"]],
    "background": P["card_bg"], "foreground": P["heading"], "tableAccent": P["primary"],
    "good": P["green"], "neutral": P["grey_bar"], "bad": P["red"], "maximum": P["primary"], "center": P["light_blue"], "minimum": P["pie_grey"],
    "null": P["grey_bar"], "hyperlink": P["mid_blue"], "visitedHyperlink": P["primary"],
    "textClasses": {
        "title": {"fontSize": 14, "fontFace": "Segoe UI Semibold", "color": P["heading"]},
        "header": {"fontSize": 12, "fontFace": "Segoe UI Semibold", "color": P["heading"]},
        "label": {"fontSize": 9, "fontFace": "Segoe UI", "color": P["text_grey"]},
        "callout": {"fontSize": 18, "fontFace": "Segoe UI Semibold", "color": P["heading"]},
    },
    "visualStyles": {
        "*": {"*": {
            "background": [{"show": True, "color": sol(P["card_bg"]), "transparency": 0}],
            "border": [{"show": False, "radius": 10}],
            "dropShadow": [{"show": False}],
            "title": [{"show": True, "fontColor": sol(P["heading"]), "fontSize": 14, "fontFamily": "Segoe UI Semibold", "alignment": "center", "background": sol(P["card_bg"])}],
            "visualHeader": [{"show": True, "foreground": sol(P["text_grey"]), "background": sol(P["card_bg"]), "transparency": 100}],
            "categoryAxis": [{"labelColor": sol(P["text_grey"]), "fontSize": 9, "fontFamily": "Segoe UI", "gridlineShow": False, "axisLineShow": False}],
            "valueAxis": [{"labelColor": sol(P["text_grey"]), "fontSize": 9, "fontFamily": "Segoe UI", "gridlineShow": False, "show": False}],
            "labels": [{"color": sol(P["text_dark"]), "fontSize": 9, "fontFamily": "Segoe UI"}],
            "legend": [{"labelColor": sol(P["text_grey"]), "fontSize": 9, "fontFamily": "Segoe UI"}],
        }},
        "page": {"*": {
            "background": [{"color": sol(P["page_bg"]), "transparency": 0}],
            "outspace": [{"color": sol(P["page_bg"]), "transparency": 0}],
        }},
        "card": {"*": {
            "labels": [{"color": sol(P["heading"]), "fontSize": 18, "fontFamily": "Segoe UI Semibold"}],
            "categoryLabels": [{"show": True, "color": sol(P["label_blue"]), "fontSize": 9, "fontFamily": "Segoe UI Semibold"}],
            "background": [{"show": True, "color": sol(P["kpi_bg"]), "transparency": 0}],
            "border": [{"show": False, "radius": 8}],
            "title": [{"show": False}],
        }},
        "slicer": {"*": {
            "header": [{"show": False}],
            "items": [{"fontColor": sol(P["heading"]), "background": sol(P["btn_bg"]), "textSize": 10, "fontFamily": "Segoe UI"}],
            "background": [{"show": True, "color": sol(P["btn_bg"]), "transparency": 0}],
            "title": [{"show": False}],
        }},
        "lineChart": {"*": {
            "lineStyles": [{"strokeWidth": 2.5, "lineStyle": "solid", "showMarker": True, "markerShape": "triangle", "markerSize": 6}],
            "dataPoint": [{"fill": sol(P["primary"])}],
        }},
        "clusteredBarChart": {"*": {"dataPoint": [{"fill": sol(P["primary"])}], "labels": [{"show": True, "color": sol(P["text_dark"]), "fontSize": 9}]}},
        "clusteredColumnChart": {"*": {"dataPoint": [{"fill": sol(P["primary"])}]}},
        "donutChart": {"*": {"labels": [{"color": sol(P["text_dark"]), "fontSize": 11, "labelStyle": "Category, percent of total"}], "legend": [{"show": False}]}},
        "pieChart": {"*": {"labels": [{"color": sol(P["text_dark"]), "fontSize": 9, "labelStyle": "Category, percent of total"}], "legend": [{"show": False}]}},
        "map": {"*": {"bubbles": [{"bubbleSize": 8}]}},
    },
}
(TH / "LOGISTICS_360_theme.json").write_text(json.dumps(theme, indent=2))
json.loads((TH / "LOGISTICS_360_theme.json").read_text())          # JSON validity check

# ------------------------------------------------------------------ icons (48x48 line icons, stroke = icon colour)
S = f'fill="none" stroke="{P["icon"]}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"'
icons = {
 "filter_sliders": '<line x1="6" y1="12" x2="42" y2="12"/><circle cx="30" cy="12" r="4" fill="#E7E7E7"/><line x1="6" y1="24" x2="42" y2="24"/><circle cx="16" cy="24" r="4" fill="#E7E7E7"/><line x1="6" y1="36" x2="42" y2="36"/><circle cx="32" cy="36" r="4" fill="#E7E7E7"/>',
 "nav_executive": '<rect x="6" y="6" width="15" height="15" rx="2"/><rect x="27" y="6" width="15" height="9" rx="2"/><rect x="6" y="27" width="15" height="9" rx="2"/><rect x="27" y="21" width="15" height="21" rx="2"/>',
 "nav_sales": '<line x1="8" y1="40" x2="42" y2="40"/><rect x="10" y="26" width="6" height="14"/><rect x="21" y="18" width="6" height="22"/><rect x="32" y="10" width="6" height="30"/><polyline points="8,20 18,12 26,15 40,5"/>',
 "nav_delivery": '<rect x="3" y="12" width="24" height="20" rx="2"/><path d="M27 18h9l8 8v6H27z"/><circle cx="13" cy="35" r="4" fill="#E7E7E7"/><circle cx="36" cy="35" r="4" fill="#E7E7E7"/>',
 "nav_customers_regions": '<circle cx="24" cy="24" r="18"/><ellipse cx="24" cy="24" rx="8" ry="18"/><line x1="6" y1="24" x2="42" y2="24"/><path d="M9 14c8 4 22 4 30 0M9 34c8-4 22-4 30 0"/>',
 "nav_predictive": '<path d="M6 34a18 18 0 0 1 36 0"/><line x1="24" y1="34" x2="33" y2="20"/><circle cx="24" cy="34" r="3" fill="#E7E7E7"/><line x1="10" y1="40" x2="38" y2="40"/>',
 "reset": '<path d="M38 22a14 14 0 0 0-25-8"/><polyline points="12,6 12,14 20,14"/><path d="M10 26a14 14 0 0 0 25 8"/><polyline points="36,42 36,34 28,34"/>',
}
for name, body in icons.items():
    (TH / "icons" / f"{name}.svg").write_text(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="48" height="48" {S}>{body}</svg>')

# ------------------------------------------------------------------ wireframe PNG
fig = plt.figure(figsize=(12.8, 7.2), dpi=100); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, W); ax.set_ylim(H, 0); ax.axis("off")
ax.add_patch(Rectangle((0, 0), W, H, fc=P["page_bg"], ec="none"))
def rbox(d, fc, r=10, ec="none", lw=0): ax.add_patch(FancyBboxPatch((d["x"] + r / 2, d["y"] + r / 2), d["w"] - r, d["h"] - r, boxstyle=f"round,pad={r/2},rounding_size={r}", fc=fc, ec=ec, lw=lw))
ax.add_patch(Rectangle((0, 0), rail["w"], H, fc=P["rail_bg"], ec="none"))
for d, lab in zip(nav, ["Executive", "Sales", "Delivery", "Customers", "Predictive"]):
    if lab == "Delivery": ax.add_patch(Circle((d["x"] + 32, d["y"] + 32), 34, fc=P["light_blue"]))
    ax.text(d["x"] + 32, d["y"] + 32, lab[:4], ha="center", va="center", fontsize=8, color=P["icon"], fontweight="bold")
ax.text(48, 64, "filter", ha="center", va="center", fontsize=8, color=P["icon"]); ax.text(48, 642, "RESET", ha="center", va="center", fontsize=10, color=P["icon"], fontweight="bold")
ax.text(title["x"], title["y"] + 20, "Page Title (20pt Segoe UI Bold)", fontsize=17, fontweight="bold", color=P["heading"], va="center")
rbox(date_pill, P["pill_bg"], 18); ax.text(date_pill["x"] + 150, date_pill["y"] + 18, "Date range slicer", ha="center", va="center", fontsize=9, color=P["heading"])
for i, t in enumerate(year_tiles):
    rbox(t, P["light_blue"] if i == 1 else P["btn_bg"], 8); ax.text(t["x"] + 28, t["y"] + 18, t["label"], ha="center", va="center", fontsize=9, color=P["heading"], fontweight="bold")
spark = [3, 5, 4, 9, 6, 12, 7, 5, 3, 4]
for i, k in enumerate(kpis):
    rbox(k, P["kpi_bg"], 8)
    ax.text(k["x"] + 10, k["y"] + 14, f"KPI {i+1} label", fontsize=8, fontweight="bold", color=P["label_blue"], va="center")
    ax.text(k["x"] + 14, k["y"] + 34, "12,345", fontsize=14, fontweight="bold", color=P["heading"], va="center")
    bw = (k["w"] - 16) / len(spark)
    for j, v in enumerate(spark):
        col = P["green"] if (j == 5 and i % 2 == 0) else P["red"] if (j == 3 and i % 3 == 1) else P["grey_bar"]
        ax.add_patch(Rectangle((k["x"] + 8 + j * bw + 2, k["y"] + k["h"] - 8 - v * 2), bw - 4, v * 2, fc=col, ec="none"))
names = ["Line + drop lines", "Donut (thin ring)", "Pie / slices", "Ranked bars", "Bubble map", "Ranked bars"]
for (key, s), nm in zip(slots.items(), names):
    rbox(s, P["card_bg"], 10)
    ax.text(s["x"] + s["w"] / 2, s["y"] + 20, f"{key}  chart title", ha="center", va="center", fontsize=12, fontweight="bold", color=P["heading"])
    ax.text(s["x"] + s["w"] / 2, s["y"] + s["h"] - 16, nm, ha="center", va="center", fontsize=9, color=P["text_grey"])
    if nm.startswith("Donut"):
        ax.add_patch(Wedge((s["x"] + s["w"] / 2, s["y"] + 150), 78, 0, 360, width=7, fc=P["light_blue"])); ax.add_patch(Wedge((s["x"] + s["w"] / 2, s["y"] + 150), 78, -90, 130, width=7, fc=P["primary"]))
    if nm.startswith("Ranked"):
        for j, wv in enumerate([0.9, 0.55, 0.45, 0.3, 0.25]): ax.add_patch(FancyBboxPatch((s["x"] + 150, s["y"] + 62 + j * 34), 190 * wv, 16, boxstyle="round,pad=0,rounding_size=8", fc=P["primary"], ec="none"))
fig.savefig(SS / "page_template_wireframe.png", dpi=100); plt.close(fig)

# side-by-side with the reference for a visual check
from PIL import Image
ref = Image.open("/mnt/user-data/uploads/1797569217692_image.png").convert("RGB"); tpl = Image.open(SS / "page_template_wireframe.png").convert("RGB")
ref = ref.resize((int(ref.width * 720 / ref.height), 720)); cmp_ = Image.new("RGB", (ref.width + tpl.width + 20, 720), "white")
cmp_.paste(ref, (0, 0)); cmp_.paste(tpl, (ref.width + 20, 0)); cmp_.save(SS / "reference_vs_template.png")
print("kpis", kpis[0], kpis[-1]); print("slots", slots["R1C1"], slots["R2C3"]); print("icons", list(icons))
