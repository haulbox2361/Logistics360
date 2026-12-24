// Query "DimProduct" | Grain: one row per product (118). Hierarchy: Department > Category > Product (each product has one category, each category one department).
// NOTE: category name "Electronics" exists twice (Category ID 13 under Footwear, 37 under Outdoors) -> use [Category Label] in visuals.
let
    Src   = Table.SelectColumns(Clean_Orders, {"Product ID","Product","Category ID","Category","Department ID","Department","Unit Price"}),
    Dist  = Table.Distinct(Src),
    Ren   = Table.RenameColumns(Dist, {{"Unit Price", "List Price"}}),
    Sorted = Table.Sort(Ren, {{"Product ID", Order.Ascending}}),
    // Category name that appears under >1 Category ID gets the department appended
    DupNames = List.Select(List.Distinct(Sorted[Category]), (n) => List.Count(List.Distinct(Table.SelectRows(Sorted, each [Category] = n)[Category ID])) > 1),
    Label = Table.AddColumn(Sorted, "Category Label", each if List.Contains(DupNames, [Category]) then [Category] & " (" & [Department] & ")" else [Category], type text),
    Check = if Table.RowCount(Label) = List.Count(List.Distinct(Label[Product ID])) then Label else error "Product ID is not unique in DimProduct"
in
    Check
