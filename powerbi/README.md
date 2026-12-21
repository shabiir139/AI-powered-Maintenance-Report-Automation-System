# Power BI Integration Guide

MaintainAI exposes a flat, analytics-ready CSV endpoint powered by **Pandas**:

```
GET http://localhost:8000/api/v1/insights/export/powerbi
```

## Option A — Live Web Connector (Recommended)
1. Open **Power BI Desktop** -> **Get Data** -> **Web**.
2. Enter: `http://localhost:8000/api/v1/insights/export/powerbi`
3. Click **Transform Data** -> **Advanced Editor** and paste [power_query_template.pq](power_query_template.pq).
4. Click **Close & Apply**.

## Option B — Direct PostgreSQL Connection
1. **Get Data** -> **PostgreSQL database**.
2. Server: `localhost:5432`, Database: `maintainai`.
3. Import tables: `maintenance_reports`, `maintenance_issues`, `recurring_clusters`, `ml_pipeline_runs`.

## Recommended Visuals
- **KPI Cards**: Total Issues, Recurring Issue Rate %, Total Downtime Hours, Estimated Downtime Cost (USD).
- **Line Chart**: Monthly Downtime Hours & Issue Count (`reported_date`).
- **Pareto Bar Chart**: Failure Mode Frequency (`failure_mode`).
- **Matrix Table**: Equipment ID -> Top Failure Mode -> Downtime Cost -> Recurring Count.

Copy the formulas from [dax_measures.dax](dax_measures.dax) into Power BI.
