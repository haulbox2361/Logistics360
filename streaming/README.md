# Streaming pipeline

    orders CSV ──┐
    risk CSV ────┼─> Kafka ─> Spark (clean) ─> PostgreSQL ─> Power BI / Tableau
    SQL database ┘

## Run
1. Install Docker Desktop. Put `DataCoSupplyChainDataset.csv` in `dataset/raw/`.
2. In `streaming/`: `docker compose up -d` (first start downloads images and Spark packages).
3. `pip install -r producers/requirements.txt`
4. `python producers/produce.py all --limit 5000` (drop `--limit` for everything; add `--rate 100` for a live demo).
5. Check: `docker compose exec postgres psql -U logistics -d logistics360 -c "select count(*) from clean_orders"`

Login for both tools: server `localhost`, port 5432, database `logistics360`, user and password `logistics` (local demo only).

## Power BI
Replace the `Clean_Orders` query with `power_bi/power_query/Clean_Orders_postgres.m`. If asked about encryption, continue unencrypted. Other queries and DAX stay. Press Refresh to see new data.
Expected totals in `documentation/dax_expected_values.csv` apply only after the full dataset is loaded.

## Tableau
Connect > PostgreSQL > table `logistics_flat`. Count orders with COUNTD([Order ID]).

## Reset
`docker compose down -v`

Note: the risk file is the saved model output, not live scoring.

## Live drill-down dashboard
With Docker and the pipeline running: `pip install psycopg2-binary`, then `python dashboard/server.py` and open http://localhost:8050.
It refreshes every 10 seconds. Click a bar to drill in; use the breadcrumb buttons to go back.
