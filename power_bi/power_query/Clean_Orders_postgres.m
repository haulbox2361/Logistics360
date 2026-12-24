// Replace the code of query "Clean_Orders" with this (keep the query name). Source: the Kafka/Spark pipeline.
let
    Source = PostgreSQL.Database("localhost:5432", "logistics360"),
    View = Source{[Schema = "public", Item = "clean_orders"]}[Data],
    Typed = Table.TransformColumnTypes(View, {
        {"Order Date", type date}, {"Ship Date", type date},
        {"Unit Price", Currency.Type}, {"Gross Sales", Currency.Type}, {"Discount Amount", Currency.Type},
        {"Net Sales", Currency.Type}, {"Benefit", Currency.Type}})
in
    Typed
