"""Send three sources into Kafka. Usage: python produce.py [orders|risk|shipping|all] [--limit N] [--rate N]"""
import argparse, csv, json, sqlite3, time
from pathlib import Path
from kafka import KafkaProducer

ROOT = Path(__file__).resolve().parents[2]
# Never send personal data into the pipeline
PRIVATE = ["Customer Email", "Customer Password", "Customer Fname", "Customer Lname", "Customer Street", "Customer Zipcode"]


def read_csv(path, encoding):            # source 1 and 2: files
    with open(path, encoding=encoding, newline="") as f:
        for row in csv.DictReader(f):
            yield {k: v for k, v in row.items() if k not in PRIVATE}


def read_database():                     # source 3: a SQL database (demo SQLite)
    db = sqlite3.connect(":memory:")
    db.execute('CREATE TABLE shipping ("Shipping Mode" TEXT, "Mode Scheduled Days" INT)')
    rows = read_csv(ROOT / "dataset/model/DimShipping.csv", "utf-8-sig")
    db.executemany("INSERT INTO shipping VALUES (?, ?)", [(r["Shipping Mode"], r["Mode Scheduled Days"]) for r in rows])
    cur = db.execute("SELECT * FROM shipping")
    names = [d[0] for d in cur.description]
    for r in cur:
        yield dict(zip(names, r))


SOURCES = {
    "orders": lambda: read_csv(ROOT / "dataset/raw/DataCoSupplyChainDataset.csv", "latin-1"),
    "risk": lambda: read_csv(ROOT / "dataset/predictions/order_risk_predictions.csv", "utf-8-sig"),
    "shipping": read_database,
}

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("source", nargs="?", default="all", choices=list(SOURCES) + ["all"])
    p.add_argument("--limit", type=int, default=0, help="rows per source (0 = all)")
    p.add_argument("--rate", type=int, default=0, help="rows per second (0 = full speed)")
    a = p.parse_args()
    producer = KafkaProducer(bootstrap_servers="localhost:9092",
                             value_serializer=lambda v: json.dumps(v).encode("utf-8"))
    for topic in (SOURCES if a.source == "all" else [a.source]):
        n = 0
        for n, row in enumerate(SOURCES[topic](), 1):
            producer.send(topic, row)
            if a.rate:
                time.sleep(1 / a.rate)
            if a.limit and n >= a.limit:
                break
        producer.flush()
        print(f"{topic}: sent {n} rows")
