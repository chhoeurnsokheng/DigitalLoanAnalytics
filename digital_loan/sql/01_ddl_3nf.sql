-- =====================================================================================
-- 01_ddl_3nf.sql  |  Digital Loan Capstone  |  PostgreSQL syntax (also runs on DuckDB)
-- Normalized 3NF schema loaded from the CLEANED file data/clean/loans_clean.csv
-- Cambodia-based data: amounts in USD, provinces instead of states.
-- Assumption: the dataset has no borrower id, so each loan = one borrower (borrower_id = loan_id).
-- =====================================================================================

-- ---------- 0. Staging (flat copy of the cleaned CSV) ----------
DROP TABLE IF EXISTS stg_loans CASCADE;
CREATE TABLE stg_loans (
    loan_id BIGINT, issue_date DATE, loan_amnt NUMERIC(12,2), annual_inc NUMERIC(14,2),
    dti NUMERIC(6,2), term_months INT, grade_score INT, int_rate NUMERIC(6,2), grade CHAR(1),
    purpose VARCHAR(50), emp_length NUMERIC(4,1), home_ownership VARCHAR(20), province VARCHAR(40),
    loan_status VARCHAR(30), is_default SMALLINT, income_missing_flag SMALLINT, income_outlier_flag SMALLINT);

-- In psql run this line (path relative to where you start psql):
\copy stg_loans FROM '../data/clean/loans_clean.csv' WITH (FORMAT csv, HEADER true)

-- ---------- 1. Lookup tables (each attribute depends only on its key -> 3NF) ----------
DROP TABLE IF EXISTS loans, borrowers, loan_statuses, loan_purposes, credit_grades, regions, home_ownership_types CASCADE;

CREATE TABLE credit_grades (
    grade_id    INTEGER PRIMARY KEY,
    grade       CHAR(1) NOT NULL UNIQUE,
    grade_score INT     NOT NULL);

CREATE TABLE loan_purposes (
    purpose_id INTEGER PRIMARY KEY,
    purpose    VARCHAR(50) NOT NULL UNIQUE);

CREATE TABLE regions (
    region_id   INTEGER PRIMARY KEY,
    province    VARCHAR(40) NOT NULL UNIQUE,
    region_name VARCHAR(20) NOT NULL);            -- used for Power BI row-level security

CREATE TABLE home_ownership_types (
    home_ownership_id INTEGER PRIMARY KEY,
    home_ownership    VARCHAR(20) NOT NULL UNIQUE);

-- is_default depends on the status (not on the loan), so it lives here to stay in 3NF
CREATE TABLE loan_statuses (
    status_id   INTEGER PRIMARY KEY,
    loan_status VARCHAR(30) NOT NULL UNIQUE,
    is_default  SMALLINT NOT NULL CHECK (is_default IN (0,1)));

-- ---------- 2. Entity tables ----------
CREATE TABLE borrowers (
    borrower_id       BIGINT PRIMARY KEY,
    annual_inc        NUMERIC(14,2) NOT NULL CHECK (annual_inc > 0),
    emp_length        NUMERIC(4,1)  NOT NULL CHECK (emp_length BETWEEN 0 AND 10),
    income_missing_flag SMALLINT NOT NULL,
    home_ownership_id INTEGER NOT NULL REFERENCES home_ownership_types(home_ownership_id),
    region_id         INTEGER NOT NULL REFERENCES regions(region_id));

CREATE TABLE loans (
    loan_id      BIGINT PRIMARY KEY,
    borrower_id  BIGINT  NOT NULL REFERENCES borrowers(borrower_id),
    grade_id     INTEGER NOT NULL REFERENCES credit_grades(grade_id),
    purpose_id   INTEGER NOT NULL REFERENCES loan_purposes(purpose_id),
    status_id    INTEGER NOT NULL REFERENCES loan_statuses(status_id),
    issue_date   DATE    NOT NULL,
    loan_amnt    NUMERIC(12,2) NOT NULL CHECK (loan_amnt BETWEEN 50 AND 10000),
    term_months  INT     NOT NULL CHECK (term_months IN (3,6,12,24)),
    int_rate     NUMERIC(6,2) NOT NULL CHECK (int_rate > 0),
    dti          NUMERIC(6,2) NOT NULL CHECK (dti BETWEEN 0 AND 100));

CREATE INDEX idx_loans_issue_date ON loans(issue_date);
CREATE INDEX idx_loans_grade      ON loans(grade_id);
CREATE INDEX idx_loans_purpose    ON loans(purpose_id);

-- ---------- 3. Populate from staging ----------
INSERT INTO credit_grades
SELECT ROW_NUMBER() OVER (ORDER BY grade), grade, MIN(grade_score) FROM stg_loans GROUP BY grade;

INSERT INTO loan_purposes
SELECT ROW_NUMBER() OVER (ORDER BY purpose), purpose FROM (SELECT DISTINCT purpose FROM stg_loans) p;

INSERT INTO home_ownership_types
SELECT ROW_NUMBER() OVER (ORDER BY home_ownership), home_ownership FROM (SELECT DISTINCT home_ownership FROM stg_loans) h;

INSERT INTO loan_statuses
SELECT ROW_NUMBER() OVER (ORDER BY loan_status), loan_status, MAX(is_default) FROM stg_loans GROUP BY loan_status;

-- Edit this mapping to match the provinces in your real data
INSERT INTO regions
SELECT ROW_NUMBER() OVER (ORDER BY province), province,
       CASE WHEN province IN ('Phnom Penh','Kandal') THEN 'Capital Region'
            WHEN province IN ('Siem Reap','Battambang','Banteay Meanchey') THEN 'North-West'
            WHEN province IN ('Sihanoukville','Kampot','Takeo') THEN 'South-Coast'
            ELSE 'East' END
FROM (SELECT DISTINCT province FROM stg_loans) s;

INSERT INTO borrowers
SELECT s.loan_id, s.annual_inc, s.emp_length, s.income_missing_flag, h.home_ownership_id, r.region_id
FROM stg_loans s
JOIN home_ownership_types h ON h.home_ownership = s.home_ownership
JOIN regions r ON r.province = s.province;

INSERT INTO loans
SELECT s.loan_id, s.loan_id, g.grade_id, p.purpose_id, st.status_id, s.issue_date,
       s.loan_amnt, s.term_months, s.int_rate, s.dti
FROM stg_loans s
JOIN credit_grades g  ON g.grade = s.grade
JOIN loan_purposes p  ON p.purpose = s.purpose
JOIN loan_statuses st ON st.loan_status = s.loan_status;

-- ---------- 4. Sanity checks (all should return 0 rows / matching counts) ----------
SELECT (SELECT COUNT(*) FROM stg_loans) AS staged, (SELECT COUNT(*) FROM loans) AS loaded;
