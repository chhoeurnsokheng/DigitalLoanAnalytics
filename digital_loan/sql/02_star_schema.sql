-- =====================================================================================
-- 02_star_schema.sql  |  Star-schema data warehouse (grain: ONE ROW PER LOAN)
-- Run after 01_ddl_3nf.sql. Dimensions use surrogate keys, fact holds measures + FKs.
-- =====================================================================================
DROP TABLE IF EXISTS fact_loans, dim_date, dim_borrower, dim_purpose, dim_grade, dim_region, dim_status CASCADE;

-- ---------- Dimensions : Start schema ----------
CREATE TABLE dim_date (
    date_key   INT PRIMARY KEY,           -- yyyymmdd
    full_date  DATE NOT NULL UNIQUE,
    year       INT, quarter INT, month_num INT, month_name VARCHAR(3),
    year_month INT,                       -- yyyymm for sorting
    day_of_month INT, is_weekend SMALLINT);

INSERT INTO dim_date
SELECT CAST(EXTRACT(YEAR FROM d)*10000 + EXTRACT(MONTH FROM d)*100 + EXTRACT(DAY FROM d) AS INT),
       d, CAST(EXTRACT(YEAR FROM d) AS INT), CAST(EXTRACT(QUARTER FROM d) AS INT), CAST(EXTRACT(MONTH FROM d) AS INT),
       CASE CAST(EXTRACT(MONTH FROM d) AS INT)
            WHEN 1 THEN 'Jan' WHEN 2 THEN 'Feb' WHEN 3 THEN 'Mar' WHEN 4 THEN 'Apr' WHEN 5 THEN 'May' WHEN 6 THEN 'Jun'
            WHEN 7 THEN 'Jul' WHEN 8 THEN 'Aug' WHEN 9 THEN 'Sep' WHEN 10 THEN 'Oct' WHEN 11 THEN 'Nov' ELSE 'Dec' END,
       CAST(EXTRACT(YEAR FROM d)*100 + EXTRACT(MONTH FROM d) AS INT),
       CAST(EXTRACT(DAY FROM d) AS INT),
       CASE WHEN EXTRACT(DOW FROM d) IN (0,6) THEN 1 ELSE 0 END
FROM (SELECT CAST(x AS DATE) AS d FROM generate_series(DATE '2023-01-01', DATE '2026-12-31', INTERVAL '1 day') AS t(x)) days;

CREATE TABLE dim_grade   (grade_key INT PRIMARY KEY, grade CHAR(1), grade_score INT, risk_tier VARCHAR(10));
INSERT INTO dim_grade SELECT grade_id, grade, grade_score,
       CASE WHEN grade_score <= 2 THEN 'Low' WHEN grade_score = 3 THEN 'Medium' ELSE 'High' END FROM credit_grades;

CREATE TABLE dim_purpose (purpose_key INT PRIMARY KEY, purpose VARCHAR(50));
INSERT INTO dim_purpose SELECT purpose_id, purpose FROM loan_purposes;

CREATE TABLE dim_region  (region_key INT PRIMARY KEY, province VARCHAR(40), region_name VARCHAR(20));
INSERT INTO dim_region SELECT region_id, province, region_name FROM regions;

CREATE TABLE dim_status  (status_key INT PRIMARY KEY, loan_status VARCHAR(30), is_default SMALLINT);
INSERT INTO dim_status SELECT status_id, loan_status, is_default FROM loan_statuses;

CREATE TABLE dim_borrower (
    borrower_key BIGINT PRIMARY KEY, annual_inc NUMERIC(14,2), income_band VARCHAR(10),
    emp_length NUMERIC(4,1), home_ownership VARCHAR(20));
INSERT INTO dim_borrower
SELECT b.borrower_id, b.annual_inc,
       CASE WHEN b.annual_inc < 3000 THEN '<3k' WHEN b.annual_inc < 8000 THEN '3-8k' ELSE '8k+' END,
       b.emp_length, h.home_ownership
FROM borrowers b JOIN home_ownership_types h USING (home_ownership_id);

-- ---------- Fact ----------
CREATE TABLE fact_loans (
    loan_id      BIGINT PRIMARY KEY,
    date_key     INT    NOT NULL REFERENCES dim_date(date_key),
    borrower_key BIGINT NOT NULL REFERENCES dim_borrower(borrower_key),
    grade_key    INT    NOT NULL REFERENCES dim_grade(grade_key),
    purpose_key  INT    NOT NULL REFERENCES dim_purpose(purpose_key),
    region_key   INT    NOT NULL REFERENCES dim_region(region_key),
    status_key   INT    NOT NULL REFERENCES dim_status(status_key),
    loan_amnt    NUMERIC(12,2) NOT NULL,
    int_rate     NUMERIC(6,2)  NOT NULL,
    dti          NUMERIC(6,2)  NOT NULL,
    term_months  INT NOT NULL,
    is_default   SMALLINT NOT NULL);

INSERT INTO fact_loans
SELECT l.loan_id,
       CAST(EXTRACT(YEAR FROM l.issue_date)*10000 + EXTRACT(MONTH FROM l.issue_date)*100 + EXTRACT(DAY FROM l.issue_date) AS INT),
       l.borrower_id, l.grade_id, l.purpose_id, b.region_id, l.status_id,
       l.loan_amnt, l.int_rate, l.dti, l.term_months, s.is_default
FROM loans l
JOIN borrowers b     ON b.borrower_id = l.borrower_id
JOIN loan_statuses s ON s.status_id   = l.status_id;

CREATE INDEX idx_fact_date ON fact_loans(date_key);
CREATE INDEX idx_fact_grade ON fact_loans(grade_key);

-- ---------- Checks ----------
SELECT COUNT(*) AS fact_rows, SUM(loan_amnt) AS total_disbursed, ROUND(CAST(AVG(is_default)*100 AS NUMERIC),2) AS default_pct FROM fact_loans;
