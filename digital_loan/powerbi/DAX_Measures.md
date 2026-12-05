# DAX Measures (paste into a table called `_Measures`)

Model: `fact_loans` (many) -> `dim_date[date_key]`, `dim_grade[grade_key]`, `dim_purpose[purpose_key]`,
`dim_region[region_key]`, `dim_borrower[borrower_key]`, `dim_status[status_key]`  (all 1:*, single direction).
Mark `dim_date` as the **Date table** (column `full_date`). Sort `month_name` by `month_num`.

```dax
-- ===== Core =====
Total Disbursed = SUM ( fact_loans[loan_amnt] )
Loan Count      = COUNTROWS ( fact_loans )
Default Count   = CALCULATE ( [Loan Count], fact_loans[is_default] = 1 )
Default Rate    = DIVIDE ( [Default Count], [Loan Count] )
Avg Interest %  = AVERAGE ( fact_loans[int_rate] )
Avg Loan Size   = DIVIDE ( [Total Disbursed], [Loan Count] )
High Risk Share = DIVIDE ( CALCULATE ( [Loan Count], fact_loans[dti] > 25 ), [Loan Count] )

-- ===== Time intelligence (MoM / YoY) =====
Disbursed PM = CALCULATE ( [Total Disbursed], DATEADD ( dim_date[full_date], -1, MONTH ) )
MoM %        = DIVIDE ( [Total Disbursed] - [Disbursed PM], [Disbursed PM] )
Disbursed LY = CALCULATE ( [Total Disbursed], SAMEPERIODLASTYEAR ( dim_date[full_date] ) )
YoY %        = DIVIDE ( [Total Disbursed] - [Disbursed LY], [Disbursed LY] )
Disbursed YTD = TOTALYTD ( [Total Disbursed], dim_date[full_date] )
Default Rate 3M =
VAR _end = MAX ( dim_date[full_date] )
RETURN
DIVIDE (
    CALCULATE ( [Default Count], DATESINPERIOD ( dim_date[full_date], _end, -3, MONTH ) ),
    CALCULATE ( [Loan Count],    DATESINPERIOD ( dim_date[full_date], _end, -3, MONTH ) ) )

-- ===== Risk & profitability (create a What-if parameter table `LGD` = 0.60, step 0.05) =====
LGD Value      = SELECTEDVALUE ( LGD[LGD], 0.6 )
Expected Loss  = SUMX ( fact_loans, fact_loans[loan_amnt] * fact_loans[is_default] * [LGD Value] )
Interest Income = SUMX ( fact_loans, fact_loans[loan_amnt] * fact_loans[int_rate] / 100 )
Net Return %   = DIVIDE ( [Interest Income] - [Expected Loss], [Total Disbursed] )

-- ===== Ranking =====
Purpose Risk Rank =
RANKX ( ALL ( dim_purpose[purpose] ), [Default Rate], , DESC, DENSE )

-- ===== Conditional formatting / KPI helpers =====
Default Rate Color = IF ( [Default Rate] > 0.12, "#C00000", IF ( [Default Rate] > 0.08, "#ED7D31", "#548235" ) )
MoM Label = IF ( ISBLANK ( [MoM %] ), "n/a", FORMAT ( [MoM %], "+0.0%;-0.0%" ) )
```

## Row-Level Security (Modeling > Manage roles)
**Static roles** (simple, easy to demo): create role `Region_Capital` with table filter on `dim_region`:
```dax
[region_name] = "Capital Region"
```
Repeat for `Region_NorthWest` ("North-West"), `Region_SouthCoast` ("South-Coast"), `Region_East` ("East").

**Dynamic role** (better): add table `security_users(user_email, region_name)`, relate it to `dim_region[region_name]`
(1:*), and on `security_users` use:
```dax
[user_email] = USERPRINCIPALNAME ()
```
Test with **Modeling > View as**. After publishing: Service > dataset > Security > add members to each role.
