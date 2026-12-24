// Query "DimCustomer" | Grain: one row per customer (20,652). Only Customer ID + Segment: no names, emails or addresses (privacy).
let
    Src   = Table.Distinct(Table.SelectColumns(Clean_Orders, {"Customer ID", "Customer Segment"})),
    Sorted = Table.Sort(Src, {{"Customer ID", Order.Ascending}}),
    // Guard: a customer must have exactly one segment
    Check = if Table.RowCount(Sorted) = List.Count(List.Distinct(Sorted[Customer ID])) then Sorted
            else error "A Customer ID maps to more than one segment"
in
    Check
