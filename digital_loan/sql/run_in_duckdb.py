"""Run the whole SQL pipeline WITHOUT installing PostgreSQL (uses DuckDB) and export the star-schema
tables to data/star_schema/*.csv for Power BI.   Usage:  python sql/run_in_duckdb.py   (from project root)"""
import duckdb, re, os
con = duckdb.connect("data/digital_loan.duckdb")
def run(path):
    txt = open(path).read()
    txt = "\n".join(l for l in txt.splitlines() if not l.strip().startswith(("--", "\\")))
    txt = re.sub(r"\s--[^\n]*", "", txt)
    for st in [s.strip() for s in txt.split(";") if s.strip()]:
        if st.upper().startswith("DROP TABLE") and "," in st.split("IF EXISTS")[1]:
            for t in st.split("IF EXISTS")[1].replace("CASCADE", "").split(","): con.execute(f"DROP TABLE IF EXISTS {t.strip()}")
            continue
        con.execute(st.replace(" CASCADE", ""))
        if st.upper().startswith("CREATE TABLE STG_LOANS"):
            con.execute("INSERT INTO stg_loans SELECT * FROM read_csv_auto('data/clean/loans_clean.csv')")
run("sql/01_ddl_3nf.sql"); run("sql/02_star_schema.sql")
os.makedirs("data/star_schema", exist_ok=True)
for t in ["fact_loans", "dim_date", "dim_borrower", "dim_purpose", "dim_grade", "dim_region", "dim_status"]:
    con.execute(f"COPY {t} TO 'data/star_schema/{t}.csv' (HEADER, DELIMITER ',')")
    print("exported", t, con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0], "rows")
