let
    Source = Csv.Document(
        Web.Contents("http://localhost:8000/api/v1/insights/export/powerbi"),
        [Delimiter=",", Columns=15, Encoding=65001, QuoteStyle=QuoteStyle.Csv]
    ),
    PromotedHeaders = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    TypedTable = Table.TransformColumnTypes(
        PromotedHeaders,
        {
            {"issue_id", Int64.Type},
            {"report_id", Int64.Type},
            {"equipment_id", type text},
            {"equipment_name", type text},
            {"component", type text},
            {"issue_title", type text},
            {"failure_mode", type text},
            {"severity", type text},
            {"downtime_hours", type number},
            {"estimated_cost_usd", type number},
            {"is_recurring", type logical},
            {"cluster_title", type text},
            {"facility", type text},
            {"technician", type text},
            {"reported_date", type date}
        }
    )
in
    TypedTable
