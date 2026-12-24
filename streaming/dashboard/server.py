"""Live dashboard. Run: python server.py  then open http://localhost:8050"""
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qsl, urlparse
import psycopg2

DB = "host=localhost dbname=logistics360 user=logistics password=logistics"
DIMS = ["Market", "Region", "Country", "Shipping Mode", "Category", "Customer Segment", "Payment Type"]
Q = lambda c: f'"{c}"'


def data(filters):
    keys = [d for d in DIMS if d in filters]          # whitelist: safe to put in SQL
    where = " AND ".join(f"o.{Q(k)} = %s" for k in keys) or "TRUE"
    cols = DIMS + ["Month", "Days"]
    sql = f'''WITH t AS (
      SELECT {", ".join("o." + Q(d) for d in DIMS)}, to_char(o."Order Date",'YYYY-MM') AS "Month",
             o."Shipping Days Actual" AS "Days", o."Shipping Days Scheduled" sched, o."Order ID" id,
             o."Net Sales" sales, o."Benefit" benefit, o."Late Delivery Risk" late, r."Predicted Probability" prob
      FROM clean_orders o LEFT JOIN order_risk r USING ("Order ID") WHERE {where})
    SELECT {", ".join(Q(c) for c in cols)}, "Shipping Mode" AS mode, GROUPING({", ".join(map(Q, cols))}) g,
      count(*), sum(late), avg(prob), count(DISTINCT id), sum(sales), sum(benefit), min(sched)
    FROM t GROUP BY GROUPING SETS (({"), (".join(map(Q, DIMS + ["Month"]))}), ("Shipping Mode","Days"), ())'''
    with psycopg2.connect(DB) as con, con.cursor() as cur:
        cur.execute(sql, [filters[k] for k in keys])
        rows = cur.fetchall()
    n = len(cols)
    out = {"dims": {d: [] for d in DIMS}, "month": [], "days": [], "total": None}
    for r in rows:
        used = [c for i, c in enumerate(cols) if not r[n + 1] >> (n - 1 - i) & 1]
        items, late, prob, orders, sales, benefit, sched = r[n + 2:]
        s = {"items": items, "late": int(late or 0), "prob": prob, "orders": orders,
             "sales": float(sales or 0), "benefit": float(benefit or 0)}
        if not used:
            out["total"] = s
        elif "Days" in used:
            out["days"].append({"mode": r[n], "days": r[cols.index("Days")], "sched": sched, "items": items})
        else:
            s["name"] = r[cols.index(used[0])]
            (out["month"] if used[0] == "Month" else out["dims"][used[0]]).append(s)
    return out


def why(filters, month):
    """Totals for a month and the month before, overall and per group."""
    y, m = map(int, month.split("-"))
    prev = f"{y - (m == 1)}-{(m - 2) % 12 + 1:02d}"
    keys = [d for d in DIMS + ["Product"] if d in filters]
    where = "".join(f" AND o.{Q(k)} = %s" for k in keys)
    dims = DIMS + ["Product"]
    cols = ", ".join(map(Q, dims))
    sql = f'''SELECT {cols}, GROUPING({cols}), to_char("Order Date",'YYYY-MM') AS mon,
      sum("Net Sales"), count(DISTINCT "Order ID"), count(*), sum("Discount Amount"), sum("Gross Sales")
      FROM clean_orders o WHERE to_char("Order Date",'YYYY-MM') IN (%s, %s){where}
      GROUP BY GROUPING SETS ({", ".join(f"(mon, {Q(d)})" for d in dims)}, (mon))'''
    with psycopg2.connect(DB) as con, con.cursor() as cur:
        cur.execute(sql, [month, prev] + [filters[k] for k in keys])
        rows = cur.fetchall()
    n = len(dims)
    out = {"month": month, "prev": prev, "total": {}, "groups": {}}
    for r in rows:
        when = "now" if r[n + 1] == month else "before"
        v = dict(zip(["sales", "orders", "items", "discount", "gross"], map(float, r[n + 2:])))
        used = [i for i in range(n) if not r[n] >> (n - 1 - i) & 1]
        if used:
            d = dims[used[0]]
            out["groups"].setdefault(d, {}).setdefault(r[used[0]], {})[when] = v["sales"]
        else:
            out["total"][when] = v
    return out


NUMS = {"Discount rate": '"Discount Rate"', "Quantity": '"Quantity"', "Unit price": '"Unit Price"', "Net sales": '"Net Sales"',
        "Benefit": '"Benefit"', "Scheduled days": '"Shipping Days Scheduled"', "Actual days": '"Shipping Days Actual"', "Late": '"Late Delivery Risk"'}


def diag(f, page):
    """Everything for the diagnostic page, all using the same filters (bound as parameters)."""
    f = dict(f)
    exprs = {**{d: Q(d) for d in DIMS + ["Product"]}, "Month": """to_char("Order Date",'YYYY-MM')"""}
    def where(skip=()):
        k = [x for x in exprs if x in f and x not in skip]
        return " AND ".join(f"{exprs[x]} = %s" for x in k) or "TRUE", [f[x] for x in k]
    with psycopg2.connect(DB) as con, con.cursor() as cur:
        def run(sql, skip=(), extra=()):
            w, p = where(skip)
            cur.execute(sql.replace("{w}", w), p + list(extra))
            return [[float(v) if type(v).__name__ == "Decimal" else v for v in r] for r in cur.fetchall()]
        agg = 'count(*), sum("Late Delivery Risk"), sum("Net Sales"), sum("Benefit")'
        groups = {d: run(f'SELECT {Q(d)}, {agg} FROM clean_orders WHERE {{w}} GROUP BY 1 ORDER BY 2 DESC') for d in DIMS}
        names = list(NUMS)
        pairs = [(a, b) for i, a in enumerate(names) for b in names[i + 1:]]
        c = run("SELECT " + ", ".join(f"corr({NUMS[a]}, {NUMS[b]})" for a, b in pairs) + " FROM clean_orders WHERE {w}")[0]
        out = {
            "total": run(f"SELECT {agg}, count(DISTINCT \"Order ID\") FROM clean_orders WHERE {{w}}")[0],
            "month": run(f'SELECT {exprs["Month"]}, {agg} FROM clean_orders WHERE {{w}} GROUP BY 1 ORDER BY 1', skip=("Month",)),
            "groups": groups, "names": names, "corr": [[a, b, v] for (a, b), v in zip(pairs, c)],
            "box": run('SELECT "Shipping Mode", min(d), percentile_cont(.25) WITHIN GROUP (ORDER BY d), percentile_cont(.5) WITHIN GROUP (ORDER BY d), percentile_cont(.75) WITHIN GROUP (ORDER BY d), max(d) FROM (SELECT "Shipping Mode", "Shipping Days Actual" d FROM clean_orders WHERE {w}) t GROUP BY 1'),
            "scatter": run('SELECT "Product", avg("Discount Rate"), sum("Benefit")/nullif(sum("Net Sales"),0), count(*) FROM clean_orders WHERE {w} GROUP BY 1 ORDER BY 4 DESC LIMIT 200'),
            "records": run('SELECT "Order ID", "Order Date", "Product", "Country", "Shipping Mode", "Net Sales", "Benefit", "Shipping Days Scheduled", "Shipping Days Actual", "Late Delivery Risk" FROM clean_orders WHERE {w} ORDER BY "Order Date" DESC, "Order Item ID" LIMIT 25 OFFSET %s', extra=(page * 25,)),
        }
    out["why"] = why(f, f["Month"]) if "Month" in f else None
    return out


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        url = urlparse(self.path)
        try:
            if url.path == "/diag":
                q = dict(parse_qsl(url.query))
                page = max(0, int(q.pop("page", 0)))
                body, kind = json.dumps(diag(q, page), default=str).encode(), "application/json"
            elif url.path == "/api":
                q = dict(parse_qsl(url.query))
                month = q.pop("why", None)
                body, kind = json.dumps(why(q, month) if month else data(q)).encode(), "application/json"
            else:
                body, kind = Path(__file__).with_name("diagnostic.html" if url.path == "/diagnostic" else "index.html").read_bytes(), "text/html; charset=utf-8"
            self.send_response(200)
        except Exception as e:
            body, kind = str(e).encode(), "text/plain"
            self.send_response(500)
        self.send_header("Content-Type", kind)
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    print("Open http://localhost:8050")
    ThreadingHTTPServer(("127.0.0.1", 8050), Handler).serve_forever()
