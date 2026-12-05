# Power BI Build Guide (the .pbix must be created in Power BI Desktop, which is Windows-only)

## 1. Load data (use the exports in `data/star_schema/`)
Home > Get data > Text/CSV for each of the 7 files, or use the Web connector so **scheduled refresh works without a gateway**:
```m
let Source = Csv.Document(Web.Contents("https://raw.githubusercontent.com/<you>/<repo>/main/data/star_schema/fact_loans.csv"),
    [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    Typed = Table.TransformColumnTypes(Promoted, {{"loan_amnt", type number}, {"int_rate", type number}, {"dti", type number},
            {"is_default", Int64.Type}, {"date_key", Int64.Type}})
in Typed
```
(public repo only; or place the CSVs in OneDrive/SharePoint and use that connector; or connect to PostgreSQL through a gateway.)
`dim_date[full_date]` must be typed **Date**.

## 2. Model view
Star schema relationships (one-to-many, single direction, dimension -> fact), then mark `dim_date` as Date table.
Hide foreign-key columns in the fact table. Paste the measures from `DAX_Measures.md`.

## 3. Report pages (screenshots go in the presentation)
| Page | Visuals |
|---|---|
| Executive Overview | KPI cards (Total Disbursed, Loan Count, Default Rate, Avg Interest %, YoY %), monthly line chart (Disbursed + Disbursed LY), slicers: Year, Grade, Region |
| Risk Analysis | Default Rate by Grade (column), by Purpose (bar, sorted), matrix Grade x Purpose with colour scale, Default Rate 3M line, Purpose Risk Rank table |
| Borrower Segments | Income band donut, Default Rate by home ownership, region filled map / bar, scatter (Avg Interest vs Default Rate by purpose), What-if LGD slider driving Net Return % |
Add drill-through (Grade -> loan detail), tooltips, and bookmarks for a clean demo.

## 4. RLS
See `DAX_Measures.md` (static + dynamic roles). Screenshot "View as" for the report.

## 5. Publish and scheduled refresh
1. Home > Publish > choose a workspace (needs a Power BI Pro licence or the free Fabric/Pro trial; check this early).
2. Service > workspace > dataset > Settings > **Data source credentials** (Anonymous for the GitHub raw URL).
3. **Scheduled refresh**: switch On, daily, pick a time, save. Click "Refresh now" once and screenshot the success status.
4. Report > Share / Publish to web (only if data is non-sensitive) and copy the link for submission.
5. "Real-time update": push a new CSV to the repo, refresh, show the dashboard changing (demo this in the presentation).
