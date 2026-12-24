// Query "DimPayment" | Grain: one row per Payment Type (4 rows: CASH, DEBIT, PAYMENT, TRANSFER)
let
    Src   = Table.Distinct(Table.SelectColumns(Clean_Orders, {"Payment Type"})),
    Sorted = Table.Sort(Src, {{"Payment Type", Order.Ascending}}),
    Result = Table.AddIndexColumn(Sorted, "Payment Key", 1, 1, Int64.Type)
in
    Table.ReorderColumns(Result, {"Payment Key", "Payment Type"})
