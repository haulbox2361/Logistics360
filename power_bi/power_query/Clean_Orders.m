// LOGISTICS 360 - Power Query: query "Clean_Orders"
// Where: Power BI Desktop > Home > Transform data > New Source > Blank Query > Advanced Editor > paste.
// First create a Text parameter "FolderPath" (Home > Manage Parameters), e.g. C:\Projects\LOGISTICS_360
// Disable load for this query later (right-click > uncheck "Enable load"); dimensions/fact are built from it in Phase 3.
let
    Source = Csv.Document(
        File.Contents(FolderPath & "\dataset\cleaned\logistics360_clean.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]
    ),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(
        Promoted,
        {
            {"Order ID", Int64.Type}, {"Order Item ID", Int64.Type},
            {"Order Date", type date}, {"Ship Date", type date},
            {"Order DateTime", type datetime}, {"Ship DateTime", type datetime},
            {"Customer ID", Int64.Type}, {"Product ID", Int64.Type},
            {"Category ID", Int64.Type}, {"Department ID", Int64.Type},
            {"Shipping Days Scheduled", Int64.Type}, {"Shipping Days Actual", Int64.Type},
            {"Shipping Delay Days", Int64.Type}, {"Late Delivery Risk", Int64.Type},
            {"Quantity", Int64.Type},
            {"Unit Price", Currency.Type}, {"Gross Sales", Currency.Type}, {"Discount Amount", Currency.Type},
            {"Net Sales", Currency.Type}, {"Benefit", Currency.Type},
            {"Discount Rate", type number}, {"Benefit Ratio", type number},
            {"Store Latitude", type number}, {"Store Longitude", type number},
            {"Customer State Invalid", type logical}
        },
        "en-US"
    ),
    // Guard: fail loudly if row count is not the validated 180,519
    RowCheck = if Table.RowCount(Typed) = 180519 then Typed else error "Row count differs from validated cleaned file (180519)"
in
    RowCheck
