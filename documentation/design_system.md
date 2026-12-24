# LOGISTICS 360 — Phase 5: Design System

Source of truth: your screenshot (784×439 px). Everything below is measured or sampled from it, then scaled to a **1280×720** Power BI canvas (×1.633).
Files: `power_bi/theme/LOGISTICS_360_theme.json` · `power_bi/theme/layout_spec.json` · `power_bi/theme/icons/*.svg` · `power_bi/screenshots/page_template_wireframe.png` · `reference_vs_template.png` (side-by-side check) · generator `python/scripts/04_generate_design_system.py`

**Honesty note:** the screenshot is small and compressed, so every colour is a pixel sample, not an exported value. Confidence: **High** = a dominant colour in a large flat area; **Medium** = sampled from thin shapes or text and judged; **Low** = inferred from context.

## 1. Colour palette
| Role | HEX | Where it appears in the reference | Confidence |
|---|---|---|---|
| Page background | `#F6F6F6` | canvas between cards | High |
| Card background | `#E7E7E7` | all chart cards, left rail | High |
| KPI tile background | `#E1E3E8` | the 6 KPI tiles (slightly cooler than cards) | High |
| **Primary blue** | `#094782` | bars, donut "Delayed", line, pie slice 1 | High |
| Light blue | `#B4D6F9` | donut "On-Time", active nav circle | High |
| Mid blue | `#2E92F0` | pie slices, map bubbles | Medium |
| Soft blue | `#6FB4F5` | lightest pie slice | Low |
| Heading / value text | `#1D4A70` | page title, chart titles, KPI values | Medium (anti-aliased text; darkest samples were `#19405C`–`#265073`) |
| KPI label text | `#28516C` | small bold KPI captions | Medium |
| Body text / data labels | `#3B3B3B` | axis names, bar labels | Medium |
| Secondary text / toolbar | `#626262` | axes, "Back / Zoom-out" | High |
| Neutral bar (sparkline) | `#B3B3B3` | KPI mini bars | High |
| "Others" slice / map land | `#C8C8C8` | pie "Others", map base | High |
| **Positive** | `#028200` | green KPI bars | High |
| **Negative / alert** | `#EE0706` | red KPI bars, red map bubble | High |
| Date pill fill | `#EDF5FB` | date-range pill | Low |
| Button (unselected) | `#F0F0F0` | year buttons | Medium |
| Nav icon stroke | `#144878` | rail icons | Medium |

**Colour rules (keep identical on all five pages):**
- The **primary measure in any chart is `#094782`**; the comparison/second series is `#B4D6F9`; a third series `#2E92F0`.
- **Late-risk uses the reference's donut logic:** late-risk = `#094782`, not late-risk = `#B4D6F9` (as "Delayed/On-time" in the reference). Red and green are **reserved** for sparkline highlight bars, the map highlight bubble and conditional formatting, exactly as in the reference.
- Greys are for neutral/context only. No other hues are introduced (no gold, teal, orange).

## 2. Typography (estimated from text heights)
| Element | Font | Size | Weight | Colour |
|---|---|---|---|---|
| Page title | Segoe UI | 20 pt | Bold | `#1D4A70` |
| Chart title (centred) | Segoe UI Semibold | 14 pt | Bold | `#1D4A70` |
| KPI label | Segoe UI Semibold | 9 pt | Bold | `#28516C` |
| KPI value | Segoe UI Semibold | 18 pt | Bold | `#1D4A70` |
| KPI secondary % (top right) | Segoe UI Semibold | 12 pt | Bold | `#1D4A70` |
| Axis, category names | Segoe UI | 9 pt | Regular | `#626262` |
| Data labels | Segoe UI | 9 pt | Regular | `#3B3B3B` |
| Donut / pie labels | Segoe UI | 11 pt / 9 pt | Regular | `#3B3B3B` |
| Slicer / button text | Segoe UI | 10 pt | Bold (years) | `#1D4A70` |
The reference's typeface looks like Segoe UI, Power BI's default. Treat it as an estimate.

## 3. Canvas and grid (1280×720, from `layout_spec.json`)
| Element | x | y | w | h | Notes |
|---|---|---|---|---|---|
| Left rail | 0 | 0 | 96 | 720 | `#E7E7E7`, full height |
| Page title | 108 | 14 | 560 | 40 | left-aligned |
| Date-range slicer (pill) | 690 | 18 | 300 | 36 | radius 18, `#EDF5FB` |
| Year tiles (2015–2018) | 1011 + 62·i | 18 | 56 | 36 | radius 8; selected = `#B4D6F9` |
| **KPI tiles ×6** | 108 + 192.4·i | 64 | 182 | 84 | radius 8, `#E1E3E8`; right edge 1252 |
| **Chart cards 3×2** | cols 108 / 493.3 / 878.7 | rows 158 / 437 | 373.3 | 267 | radius 10, `#E7E7E7`, gap 12 |
| Filter drawer (overlay, hidden by default) | 108 | 64 | 250 | 640 | slicer dropdowns, 34 h, 58 pitch |
| Tooltip page | — | — | 320 | 200 | same card style |

Margins: left of content 108, right 28, bottom 16. A card may span two columns (width 758.6) when a visual needs more room. **Row heights are 267 each**: the reference's first row looks shorter only because its screenshot is cropped at the bottom.

**Slot rule for all pages:** 6 KPI tiles + up to 6 chart slots (2 rows × 3 columns), as in the reference. Extra analysis from the page briefs goes into **drill-down hierarchies, tooltips, drill-through pages and the filter drawer**, not into a denser page. This keeps all five pages visually identical in structure.

## 4. Component specifications
**KPI tile** (6 per page): rounded rectangle `#E1E3E8` + native Card (label top-left 9 pt bold `#28516C`, value 18 pt bold `#1D4A70` below) + a small column chart (sparkline) in the lower 30 px: no axes, no gridlines, no labels, bar gap ≈ 25%, bars `#B3B3B3`, highlight bar green `#028200` (best), red `#EE0706` (worst/alert). The sparkline plots the tile's measure by month; the colours come from conditional formatting on a rule measure (built in Phase 6). Optional % in the top-right (e.g. share of total).

**Chart card:** background `#E7E7E7`, radius 10, **no border, no shadow** (none visible in the reference), title centred 14 pt bold `#1D4A70`, inner padding 12, gridlines off, axis lines off, value axis hidden where data labels are shown.

**Visual types as shown in the reference:**
| Reference visual | Spec |
|---|---|
| Line with stems | Smooth line `#094782` 2.5 pt, triangle markers, data labels above, vertical stems from each point to the axis (`#7896B3`, 1 pt), category axis month names |
| Donut | Very thin ring (inner radius 90%), two slices `#094782` / `#B4D6F9`, outside labels with leader lines "Category percent" 11 pt, empty centre |
| Pie | 4–5 slices in blues `#094782` `#2E92F0` `#6FB4F5` plus grey `#C8C8C8` "Others", outside labels with leader lines, no legend |
| Horizontal ranked bars | Bars `#094782`, category names left, value label at bar end (K/M format), rounded bar ends, top N |
| Bubble map | Grey base map, blue bubbles `#2E92F0`, highest-value bubble in red `#EE0706` via conditional formatting |

**Slicers:** year tiles (unselected `#F0F0F0`, selected `#B4D6F9`, text `#1D4A70`), date range pill, other filters as dropdowns in the filter drawer (`#F0F0F0`, radius 8, 10 pt).

**Navigation rail:** 64×64 circular buttons, transparent by default, **selected = `#B4D6F9` circle**, icons `#144878`. Top: slicer-sliders icon opens the filter drawer (bookmark). Bottom: RESET button (bookmark that clears all filters). Page icons (SVGs in `icons/`): Executive (grid), Sales (bars + trend), Delivery (truck), Customers & Regions (globe), Predictive (gauge).

**Borders, spacing:** card gap 12 px; content margin 12 px between rail and content; no card borders; corner radius 10 (cards), 8 (KPI/buttons), 18 (date pill).

## 5. What Power BI cannot reproduce exactly (and the closest alternative)
| Reference feature | Limitation | Closest practical option |
|---|---|---|
| "Back / Zoom-out / Lin / ?" toolbars | They belong to the paid ZoomCharts custom visuals | Native drill-down with the visual header showing only drill icons (grey `#626262`, shown on hover) |
| Stems under the line chart | Power BI line charts have no drop lines | Line chart with **error bars** (lower bound = 0, grey-blue thin lines). Fallback: combo line + very thin columns. Check which your Desktop version supports |
| Pie with serrated 3D edge | Native pie is flat | Flat pie with the same colours (ZoomCharts styling skipped) |
| Rounded bar ends | Depends on your Desktop version | Use the bar corner-radius setting if present; otherwise square ends |
| Map | Requires map visuals enabled in your tenant/Desktop | Map or Azure Maps visual, grayscale style, bubble colour rules as above |
| Rounded outer frame and the "zoomcharts.com" watermark | Screenshot artefacts | Not reproduced |
| KPI tile with sparkline | No single native visual | Card + column chart layered on a rounded tile (spec above) |
| Exact colours | Sampled from a small compressed image | Estimates; change them in one place by editing the theme JSON |

## 6. How to apply
1. **View > Themes > Browse for themes** → `LOGISTICS_360_theme.json`. It sets palette, fonts, card backgrounds, page background, text classes and chart defaults. Visual-specific shapes in section 4 (donut ring thickness, stems, map style, drill header) are set manually per visual.
2. **Page size:** View > Page view; Format page > Canvas settings > Type: **Custom 1280 × 720**.
3. Build the first page's frame once (rail buttons, title, date pill, year tiles, 6 KPI tiles, 6 empty slots) and **duplicate the page** four times, then change content only. Positions are in `layout_spec.json` (Format > General > Properties > Position/Size).
4. Import the SVG icons through each button's *Icon* settings (Custom icon).
5. Compare against `reference_vs_template.png`.

**Not yet verified in Power BI Desktop:** the theme JSON parses correctly, but I cannot confirm in this environment that every property is applied by your Desktop version; properties it doesn't recognise are ignored, so import it and check the first page. Report anything that doesn't match and I'll adjust the theme.
