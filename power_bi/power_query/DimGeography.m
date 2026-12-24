// Query "DimGeography" | Grain: one row per Market + Region + Country (167 rows). Country alone is NOT unique: United States spans 4 regions.
let
    Src   = Table.SelectColumns(Clean_Orders, {"Market", "Region", "Country"}),
    Dist  = Table.Distinct(Src),
    Sorted = Table.Sort(Dist, {{"Market", Order.Ascending}, {"Region", Order.Ascending}, {"Country", Order.Ascending}}),
    Keyed = Table.AddIndexColumn(Sorted, "Geography Key", 1, 1, Int64.Type),
    Result = Table.ReorderColumns(Keyed, {"Geography Key", "Market", "Region", "Country"})
in
    Result
