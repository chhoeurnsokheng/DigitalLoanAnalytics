# Digital Loan Analytics: SDF Data Analytics

**Business question:** Which borrower and loan characteristics drive default, and how should a digital lender
price and allocate its budget to maximise profit?

> **IMPORTANT: the data in this repo is a PLACEHOLDER (synthetic, Cambodia-based, USD).** `data/00_generate_placeholder_data.py` creates a messy


## Structure
```
data/raw/loans_raw.csv             raw (untouched)          data/clean/loans_clean.csv  cleaned
data/clean/audit_metrics.json      cleaning counts          data/star_schema/*.csv      Power BI import files

```

## Still manual (cannot be scripted)
1. Replace placeholder data with real data and re-run (update the date window/rules in cleaning if needed).
2. Build the `.pbix` in Power BI Desktop, add RLS, publish, schedule refresh, copy the cloud link.
3. Excel extras: run the **ToolPak** tests and screenshot them, run **Solver** and **Goal Seek** once from the UI,
   add **PivotTables / Slicers / Timeline** on `4_Dashboard` (the sheet already has chart-ready tables and charts).
4. Re-read every interpretation sentence against your real results, then write your own conclusions.
