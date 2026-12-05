# Digital Loan Analytics: SDF Data Analytics Capstone

**Business question:** Which borrower and loan characteristics drive default, and how should a digital lender
price and allocate its budget to maximise profit?

> **IMPORTANT: the data in this repo is a PLACEHOLDER (synthetic, Cambodia-based, USD).** `data/00_generate_placeholder_data.py` creates a messy
> sample so every pipeline runs end to end. The brief requires authentic data: replace
> `data/raw/loans_raw.csv` with your real extract (same column names, or edit the scripts), then re-run steps 1-5.

## Structure
```
data/raw/loans_raw.csv             raw (untouched)          data/clean/loans_clean.csv  cleaned
data/clean/audit_metrics.json      cleaning counts          data/star_schema/*.csv      Power BI import files
sql/01_ddl_3nf.sql  02_star_schema.sql  03_window_functions.sql   run_in_duckdb.py (no Postgres needed)
notebooks/01_cleaning  02_eda  03_hypothesis_tests  04_ml_models (.ipynb, executed)
excel/Digital_Loan_Analysis.xlsx   tabs 1..8 (raw, cleaned, hypothesis, dashboard, regression, what-if, solver, audit log)
excel/build_workbook.py            regenerates the workbook from the CSVs
powerbi/DAX_Measures.md  POWERBI_BUILD_GUIDE.md   (the .pbix itself is built in Power BI Desktop)
docs/PRESENTATION_OUTLINE.md  figures/
```

## Re-run order
```bash
pip install -r requirements.txt
python data/00_generate_placeholder_data.py         # skip when you have real data
cd notebooks && python 01_cleaning.py && cd ..      # or run 01_cleaning.ipynb  -> data/clean/*
python sql/run_in_duckdb.py                         # builds 3NF + star schema, exports data/star_schema/*.csv
cd excel && python build_workbook.py                # then open in Excel once so formulas recalculate
# notebooks 02-04 run in Jupyter (outputs already saved)
```

## Still manual (cannot be scripted)
1. Replace placeholder data with real data and re-run (update the date window/rules in cleaning if needed).
2. Build the `.pbix` in Power BI Desktop, add RLS, publish, schedule refresh, copy the cloud link.
3. Excel extras: run the **ToolPak** tests and screenshot them, run **Solver** and **Goal Seek** once from the UI,
   add **PivotTables / Slicers / Timeline** on `4_Dashboard` (the sheet already has chart-ready tables and charts).
4. Re-read every interpretation sentence against your real results, then write your own conclusions.
