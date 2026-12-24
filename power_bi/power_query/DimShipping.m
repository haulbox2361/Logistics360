// Query "DimShipping" | Grain: one row per Shipping Mode (4 rows). Each mode has exactly one scheduled-days value (verified).
let
    Src   = Table.SelectColumns(Clean_Orders, {"Shipping Mode", "Shipping Days Scheduled"}),
    Dist  = Table.Distinct(Src),
    Ren   = Table.RenameColumns(Dist, {{"Shipping Days Scheduled", "Mode Scheduled Days"}}),
    Sorted = Table.Sort(Ren, {{"Mode Scheduled Days", Order.Ascending}}),
    Keyed = Table.AddIndexColumn(Sorted, "Shipping Key", 1, 1, Int64.Type),
    Result = Table.ReorderColumns(Keyed, {"Shipping Key", "Shipping Mode", "Mode Scheduled Days"})
in
    Result
// After loading: sort [Shipping Mode] by [Mode Scheduled Days] so slicers/axes read Same Day, First, Second, Standard.
