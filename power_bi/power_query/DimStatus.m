// Query "DimStatus" | Grain: one row per Order Status + Delivery Status combination that occurs (23 rows)
let
    Src   = Table.Distinct(Table.SelectColumns(Clean_Orders, {"Order Status", "Delivery Status"})),
    Sorted = Table.Sort(Src, {{"Order Status", Order.Ascending}, {"Delivery Status", Order.Ascending}}),
    Keyed = Table.AddIndexColumn(Sorted, "Status Key", 1, 1, Int64.Type)
in
    Table.ReorderColumns(Keyed, {"Status Key", "Order Status", "Delivery Status"})
