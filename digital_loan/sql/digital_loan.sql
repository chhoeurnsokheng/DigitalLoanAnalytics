DROP TABLE IF EXISTS stg_loans CASCADE;
CREATE TABLE stg_loans
(
    loan_id             BIGINT,
    issue_date          DATE,
    loan_amnt           NUMERIC(12, 2),
    annual_inc          NUMERIC(14, 2),
    dti                 NUMERIC(6, 2),
    term_months         INT,
    grade_score         INT,
    int_rate            NUMERIC(6, 2),
    grade               CHAR(1),
    purpose             VARCHAR(50),
    emp_length          NUMERIC(4, 1),
    home_ownership      VARCHAR(20),
    province            VARCHAR(40),
    loan_status         VARCHAR(30),
    is_default          SMALLINT,
    income_missing_flag SMALLINT,
    income_outlier_flag SMALLINT
);

\copy public.stg_loans FROM '/Users/chhoeurnsokheng/Documents/ISTAD-Data Analytic SDF/Final-project/DigitalLoanAnalytics/digital_loan/data/clean/loans_clean.csv' WITH (FORMAT CSV, HEADER TRUE);


select count(*)
from public.stg_loans;

SELECT COUNT(*) AS total_rows
FROM stg_loans;

SELECT COUNT(*) AS total_loans
FROM public.stg_loans;

CREATE TABLE credit_grades
(
    grade_id    INTEGER primary key,
    grade       char(1) NOT NULL UNIQUE,
    grade_score INT
);

CREATE TABLE loan_purpose
(
    purpose_id INTEGER primary key,
    purpose    VARCHAR(60) NOT NULL UNIQUE
);

CREATE TABLE regions
(
    region_id   INTEGER PRIMARY KEY,
    province    VARCHAR(40) NOT NULL UNIQUE,
    region_name VARCHAR(20) NOT NULL
);

CREATE TABLE home_ownership_types
(
    home_ownership_id INTEGER PRIMARY KEY,
    home_ownership    VARCHAR(20) NOT NULL
);

-- is_default depends on the status (not on the loan), so it lives here to stay in 3NF
CREATE TABLE loan_statuses
(
    status_id   INTEGER PRIMARY KEY,
    loan_status VARCHAR(30) NOT NULL UNIQUE,
    is_default  SMALLINT    NOT NULL CHECK (is_default IN (0, 1))
);


-- ---------- 2. Entity tables ----------
CREATE TABLE borrowers
(
    borrower_id         BIGINT PRIMARY KEY,
    annual_inc          NUMERIC(14, 2) NOT NULL CHECK (annual_inc > 0),
    emp_length          NUMERIC(4, 1)  NOT NULL CHECK (emp_length BETWEEN 0 AND 10),
    income_missing_flag SMALLINT       NOT NULL,
    home_ownership_id   INTEGER        NOT NULL REFERENCES home_ownership_types (home_ownership_id),
    region_id           INTEGER        NOT NULL REFERENCES regions (region_id)
);

CREATE TABLE loans
(
    loan_id     BIGINT PRIMARY KEY,
    borrower_id BIGINT         NOT NULL REFERENCES borrowers (borrower_id),
    grade_id    INTEGER        NOT NULL REFERENCES credit_grades (grade_id),
    purpose_id  INTEGER        NOT NULL REFERENCES loan_purposes (purpose_id),
    status_id   INTEGER        NOT NULL REFERENCES loan_statuses (status_id),
    issue_date  DATE           NOT NULL,
    loan_amnt   NUMERIC(12, 2) NOT NULL CHECK (loan_amnt BETWEEN 50 AND 10000),
    term_months INT            NOT NULL CHECK (term_months IN (3, 6, 12, 24)),
    int_rate    NUMERIC(6, 2)  NOT NULL CHECK (int_rate > 0),
    dti         NUMERIC(6, 2)  NOT NULL CHECK (dti BETWEEN 0 AND 100)
);


CREATE INDEX idx_loans_issue_date ON loans(issue_date);
CREATE INDEX idx_loans_grade      ON loans(grade_id);
CREATE INDEX idx_loans_purpose    ON loans(purpose_id);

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




DROP TABLE IF EXISTS fact_loans, dim_date, dim_borrower, dim_purpose, dim_grade, dim_region, dim_status CASCADE;

-- ---------- Dimensions ----------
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