// Query "DimDate"  | Grain: one row per calendar day, 2015-01-01 to 2018-12-31 (covers order dates AND ship dates up to 2018-02-06)
// After loading: Table tools > Mark as date table > column [Date]. Sort [Month Name] by [Month Number], [Day of Week] by [Day of Week Number].
let
    StartDate = #date(2015, 1, 1),
    EndDate   = #date(2018, 12, 31),
    Days      = List.Dates(StartDate, Duration.Days(EndDate - StartDate) + 1, #duration(1, 0, 0, 0)),
    T0        = Table.FromList(Days, Splitter.SplitByNothing(), {"Date"}, null, ExtraValues.Error),
    T1        = Table.TransformColumnTypes(T0, {{"Date", type date}}),
    Add       = Table.AddColumn(T1, "Date Key", each Date.Year([Date]) * 10000 + Date.Month([Date]) * 100 + Date.Day([Date]), Int64.Type),
    Add2      = Table.AddColumn(Add, "Year", each Date.Year([Date]), Int64.Type),
    Add3      = Table.AddColumn(Add2, "Quarter", each "Q" & Text.From(Date.QuarterOfYear([Date])), type text),
    Add4      = Table.AddColumn(Add3, "Month Number", each Date.Month([Date]), Int64.Type),
    Add5      = Table.AddColumn(Add4, "Month Name", each Date.ToText([Date], "MMM", "en-US"), type text),
    Add6      = Table.AddColumn(Add5, "Year-Month", each Date.ToText([Date], "yyyy-MM", "en-US"), type text),
    Add7      = Table.AddColumn(Add6, "Year-Month Key", each Date.Year([Date]) * 100 + Date.Month([Date]), Int64.Type),
    Add8      = Table.AddColumn(Add7, "Day of Week", each Date.ToText([Date], "ddd", "en-US"), type text),
    Add9      = Table.AddColumn(Add8, "Day of Week Number", each Date.DayOfWeek([Date], Day.Monday) + 1, Int64.Type),
    Add10     = Table.AddColumn(Add9, "Trend Window",
                    each if [Date] <= #date(2017, 9, 30) then "Jan 2015 - Sep 2017" else "Oct 2017 onward (structure change)", type text),
    Ordered   = Table.SelectColumns(Add10, {"Date Key","Date","Year","Quarter","Month Number","Month Name","Year-Month","Year-Month Key","Day of Week","Day of Week Number","Trend Window"})
in
    Ordered
