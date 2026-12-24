// Query "FactOrderItems" | Grain: one row per ORDER ITEM (180,519 rows). Order ID repeats (65,752 distinct orders) -> always DISTINCTCOUNT it.
// Run order: Clean_Orders, DimGeography, DimShipping, DimPayment, DimStatus first (Power BI resolves this automatically via references).
let
    Src = Clean_Orders,
    OD  = Table.AddColumn(Src, "Order Date Key", each Date.Year([Order Date]) * 10000 + Date.Month([Order Date]) * 100 + Date.Day([Order Date]), Int64.Type),
    SD  = Table.AddColumn(OD,  "Ship Date Key",  each Date.Year([Ship Date])  * 10000 + Date.Month([Ship Date])  * 100 + Date.Day([Ship Date]),  Int64.Type),

    G1  = Table.NestedJoin(SD, {"Market", "Region", "Country"}, DimGeography, {"Market", "Region", "Country"}, "g", JoinKind.LeftOuter),
    G2  = Table.ExpandTableColumn(G1, "g", {"Geography Key"}),
    S1  = Table.NestedJoin(G2, {"Shipping Mode"}, DimShipping, {"Shipping Mode"}, "s", JoinKind.LeftOuter),
    S2  = Table.ExpandTableColumn(S1, "s", {"Shipping Key"}),
    P1  = Table.NestedJoin(S2, {"Payment Type"}, DimPayment, {"Payment Type"}, "p", JoinKind.LeftOuter),
    P2  = Table.ExpandTableColumn(P1, "p", {"Payment Key"}),
    T1  = Table.NestedJoin(P2, {"Order Status", "Delivery Status"}, DimStatus, {"Order Status", "Delivery Status"}, "t", JoinKind.LeftOuter),
    T2  = Table.ExpandTableColumn(T1, "t", {"Status Key"}),

    Cols = Table.SelectColumns(T2, {
        "Order ID", "Order Item ID", "Order Date Key", "Ship Date Key", "Customer ID", "Product ID",
        "Geography Key", "Shipping Key", "Payment Key", "Status Key",
        "Quantity", "Unit Price", "Gross Sales", "Discount Amount", "Discount Rate", "Net Sales",
        "Benefit", "Benefit Ratio", "Shipping Days Scheduled", "Shipping Days Actual", "Shipping Delay Days", "Late Delivery Risk"}),

    // Guards: no row multiplication, no unmatched keys
    RowsOK = Table.RowCount(Cols) = Table.RowCount(Src),
    KeysOK = List.NonNullCount(Cols[Geography Key]) = Table.RowCount(Cols) and List.NonNullCount(Cols[Shipping Key]) = Table.RowCount(Cols)
             and List.NonNullCount(Cols[Payment Key]) = Table.RowCount(Cols) and List.NonNullCount(Cols[Status Key]) = Table.RowCount(Cols),
    Result = if RowsOK and KeysOK then Cols else error "FactOrderItems failed row-count or key-match check"
in
    Result
