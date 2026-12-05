-- =====================================================================================
-- 03_window_functions.sql  |  Advanced analytics on the star schema
-- RANK, DENSE_RANK, LAG, LEAD -> MoM and YoY growth + actionable business insights
-- =====================================================================================

-- Q1. Monthly disbursement with MoM %, YoY %, and next-month look-ahead (LAG / LEAD)
WITH monthly AS (
    SELECT d.year_month, d.year, d.month_num,
           SUM(f.loan_amnt) AS disbursed, COUNT(*) AS loans
    FROM fact_loans f JOIN dim_date d USING (date_key)
    GROUP BY d.year_month, d.year, d.month_num)
SELECT year_month, disbursed, loans,
       LAG(disbursed, 1)  OVER w AS prev_month,
       ROUND(CAST(100.0 * (disbursed - LAG(disbursed, 1)  OVER w) / NULLIF(LAG(disbursed, 1)  OVER w, 0) AS NUMERIC), 2) AS mom_pct,
       ROUND(CAST(100.0 * (disbursed - LAG(disbursed, 12) OVER w) / NULLIF(LAG(disbursed, 12) OVER w, 0) AS NUMERIC), 2) AS yoy_pct,
       LEAD(disbursed, 1) OVER w AS next_month
FROM monthly
WINDOW w AS (ORDER BY year_month)
ORDER BY year_month;
-- INSIGHT: Months with negative MoM that repeat each year show seasonality. Schedule marketing and
-- liquidity ahead of the dip, and use YoY (not MoM) to judge real growth because it removes seasonality.

-- Q2. Rank purposes by default risk and by volume (RANK vs DENSE_RANK)
WITH p AS (
    SELECT pu.purpose, COUNT(*) AS loans, SUM(f.loan_amnt) AS disbursed, AVG(f.is_default) AS default_rate
    FROM fact_loans f JOIN dim_purpose pu USING (purpose_key)
    GROUP BY pu.purpose)
SELECT purpose, loans, disbursed,
       ROUND(CAST(100 * default_rate AS NUMERIC), 2) AS default_pct,
       RANK()       OVER (ORDER BY default_rate DESC) AS risk_rank,
       DENSE_RANK() OVER (ORDER BY disbursed DESC)    AS volume_rank
FROM p ORDER BY risk_rank;
-- INSIGHT: A purpose with high volume rank AND high risk rank is where losses concentrate. Tighten
-- limits or raise pricing there first. A low-risk, low-volume purpose is a growth opportunity.

-- Q3. Rank grades by profit proxy inside each year (PARTITION BY year)
WITH g AS (
    SELECT d.year, gr.grade, COUNT(*) AS loans, SUM(f.loan_amnt) AS disbursed,
           AVG(f.int_rate) AS avg_rate, AVG(f.is_default) AS default_rate
    FROM fact_loans f JOIN dim_date d USING (date_key) JOIN dim_grade gr USING (grade_key)
    GROUP BY d.year, gr.grade)
SELECT year, grade, loans, disbursed,
       ROUND(CAST(avg_rate AS NUMERIC), 2) AS avg_rate_pct,
       ROUND(CAST(100 * default_rate AS NUMERIC), 2) AS default_pct,
       ROUND(CAST(avg_rate - 100 * default_rate * 0.6 AS NUMERIC), 2) AS net_return_pct,   -- 0.6 = assumed LGD
       DENSE_RANK() OVER (PARTITION BY year ORDER BY avg_rate - 100 * default_rate * 0.6 DESC) AS profit_rank
FROM g ORDER BY year, profit_rank;
-- INSIGHT: If the top-ranked grade changes between years, risk-adjusted profitability is shifting.
-- Re-balance the budget (see Excel Solver sheet) toward grades that rank first on net return.

-- Q4. Rolling 3-month default rate and its change vs previous month (moving window + LAG)
WITH m AS (
    SELECT d.year_month, SUM(f.is_default) AS defaults, COUNT(*) AS loans
    FROM fact_loans f JOIN dim_date d USING (date_key) GROUP BY d.year_month)
SELECT year_month, loans, defaults,
       ROUND(CAST(100.0 * defaults / loans AS NUMERIC), 2) AS default_pct,
       ROUND(CAST(100.0 * SUM(defaults) OVER (ORDER BY year_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW)
                  / SUM(loans)    OVER (ORDER BY year_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW) AS NUMERIC), 2) AS rolling_3m_default_pct,
       ROUND(CAST(100.0 * defaults / loans - LAG(100.0 * defaults / loans) OVER (ORDER BY year_month) AS NUMERIC), 2) AS change_pts
FROM m ORDER BY year_month;
-- INSIGHT: A rolling default rate that rises for several consecutive months is an early-warning signal.
-- Trigger a credit-policy review (cut-offs, DTI caps) before losses show up in the P&L.

-- Q5. Highest-risk region each year (RANK inside a partition, then keep rank 1)
WITH r AS (
    SELECT d.year, rg.region_name, COUNT(*) AS loans, AVG(f.is_default) AS default_rate,
           RANK() OVER (PARTITION BY d.year ORDER BY AVG(f.is_default) DESC) AS rk
    FROM fact_loans f JOIN dim_date d USING (date_key) JOIN dim_region rg USING (region_key)
    GROUP BY d.year, rg.region_name)
SELECT year, region_name, loans, ROUND(CAST(100 * default_rate AS NUMERIC), 2) AS default_pct
FROM r WHERE rk = 1 ORDER BY year;
-- INSIGHT: Persistent worst region across years justifies region-specific underwriting rules or
-- collection resources. Use this with the Power BI RLS roles so regional managers see their own risk.
