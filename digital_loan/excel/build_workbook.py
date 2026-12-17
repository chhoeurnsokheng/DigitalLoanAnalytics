
import json
import numpy as np
import pandas as pd
from pathlib import Path
from scipy.optimize import linprog
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.chart import LineChart, BarChart, Reference
from openpyxl.formatting.rule import CellIsRule
from openpyxl.utils import get_column_letter as L

# Resolve project directories
SCRIPT_DIR = Path(__file__).resolve().parent
PROJECT_DIR = SCRIPT_DIR.parent

RAW_PATH = PROJECT_DIR / "data" / "raw" / "loans_raw.csv"
CLEAN_PATH = PROJECT_DIR / "data" / "clean" / "loans_clean.csv"
AUDIT_PATH = PROJECT_DIR / "data" / "clean" / "audit_metrics.json"

# Validate input files
for path in [RAW_PATH, CLEAN_PATH, AUDIT_PATH]:
    if not path.exists():
        raise FileNotFoundError(f"Required file not found: {path}")

# Load datasets
raw = pd.read_csv(RAW_PATH)
cl = pd.read_csv(CLEAN_PATH, parse_dates=["issue_date"])

with open(AUDIT_PATH, "r") as f:
    au = json.load(f)

NR, NC = len(raw) + 1, len(cl) + 1         # last data row on each sheet

F = "Arial"
H = Font(name=F, bold=True, color="FFFFFF"); HF = PatternFill("solid", fgColor="1F4E78")
SUB = PatternFill("solid", fgColor="DDEBF7"); YEL = PatternFill("solid", fgColor="FFFF00")
BLUE = Font(name=F, color="0000FF"); BLK = Font(name=F); GRN = Font(name=F, color="008000")
B = Font(name=F, bold=True); TITLE = Font(name=F, bold=True, size=14, color="1F4E78")
thin = Side(style="thin", color="BFBFBF"); BOX = Border(left=thin, right=thin, top=thin, bottom=thin)

wb = Workbook()
def sheet(name, first=False):
    ws = wb.active if first else wb.create_sheet(name)
    ws.title = name; ws.sheet_view.showGridLines = False if not name[0] in "12" else True
    return ws
def put(ws, ref, v, font=BLK, fmt=None, fill=None, bold=False, wrap=False, border=False):
    c = ws[ref]; c.value = v; c.font = Font(name=F, bold=bold or font.bold, color=font.color, size=font.size)
    if fmt: c.number_format = fmt
    if fill: c.fill = fill
    if wrap: c.alignment = Alignment(wrap_text=True, vertical="top")
    if border: c.border = BOX
    return c
def header(ws, row, labels, col=1):
    for i, t in enumerate(labels):
        c = ws.cell(row=row, column=col + i, value=t); c.font = H; c.fill = HF
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); c.border = BOX
def widths(ws, d):
    for k, v in d.items(): ws.column_dimensions[k].width = v
def R(col): return f"'2_Cleaned_Data'!${col}$2:${col}${NC}"

# =================================== 1_Raw_Data =========================================
ws = sheet("1_Raw_Data", True)
header(ws, 1, list(raw.columns))
for r in raw.itertuples(index=False):
    ws.append([None if (isinstance(v, float) and np.isnan(v)) else v for v in r])
for row in ws.iter_rows(min_row=2):
    for c in row: c.font = BLK
ws.freeze_panes = "A2"; widths(ws, {L(i): 16 for i in range(1, 14)})

# =================================== 2_Cleaned_Data =====================================
ws = sheet("2_Cleaned_Data")
cols = list(cl.columns)   # A..Q
forms = ["Amount_Valid", "DTI_Valid", "Accuracy_Check", "Timeliness_Check", "Consistency_Check",
         "Uniqueness_Check", "Completeness_Check", "Income_Band"]
header(ws, 1, cols + forms)
for i, rec in enumerate(cl.itertuples(index=False), start=2):
    for j, v in enumerate(rec, start=1):
        if isinstance(v, pd.Timestamp): v = v.to_pydatetime()
        c = ws.cell(row=i, column=j, value=v); c.font = BLK
    ws.cell(row=i, column=2).number_format = "yyyy-mm-dd"
    f = [f'=IF(AND(C{i}>0,C{i}<=10000),"Valid","Invalid")',
         f'=IF(AND(E{i}>=0,E{i}<=100),"Valid","Invalid")',
         f'=IF(C{i}>10*D{i},"Check","OK")',
         f'=IF(AND(B{i}>=DATE(2023,1,1),B{i}<=TODAY()),"OK","Out")',
         f'=IF(EXACT(J{i},PROPER(TRIM(CLEAN(J{i})))),"OK","Fix")',
         f'=IF(COUNTIF($A$2:$A${NC},A{i})=1,"Unique","Duplicate")',
         f'=IF(COUNTBLANK(A{i}:Q{i})=0,"Complete","Missing")',
         f'=IF(D{i}<3000,"<3k",IF(D{i}<8000,"3-8k","8k+"))']
    for k, fx in enumerate(f, start=18):
        ws.cell(row=i, column=k, value=fx).font = BLK
for c in range(18, 26): ws.cell(row=1, column=c).fill = PatternFill("solid", fgColor="548235")
ws.freeze_panes = "B2"; widths(ws, {L(i): 15 for i in range(1, 26)})

# =================================== 3_Hypothesis_Testing ===============================
ws = sheet("3_Hypothesis_Testing")
widths(ws, {"A": 34, "B": 18, "C": 18, "D": 18, "E": 18, "F": 18, "G": 18, "H": 50})
put(ws, "A1", "Hypothesis Testing  (alpha = 0.05)", TITLE)
put(ws, "A2", "All statistics are live formulas on 2_Cleaned_Data and reproduce the Data Analysis ToolPak output "
              "(t-Test Unequal Variances, Anova Single Factor, chi-square). Also run the ToolPak yourself and paste a screenshot beside each test.", wrap=True)
ws.merge_cells("A2:H2"); ws.row_dimensions[2].height = 32
put(ws, "A4", "Significance level (alpha)", B); put(ws, "B4", 0.05, BLUE, "0.00", YEL)

# ---- Test 1: Welch t-test
put(ws, "A6", "TEST 1: Two-sample t-test (unequal variances)", B, fill=SUB); ws.merge_cells("A6:H6")
put(ws, "A7", "H0: mean loan amount is equal for defaulted and non-defaulted loans (mu1 = mu0)")
put(ws, "A8", "H1: mean loan amount differs (mu1 != mu0)   [two-tailed]")
header(ws, 9, ["", "Defaulted (1)", "Not defaulted (0)"])
O, C_, Hh, I_ = R("O"), R("C"), R("H"), R("I")
put(ws, "A10", "Count (n)"); put(ws, "B10", f"=COUNTIF({O},1)", fmt="#,##0"); put(ws, "C10", f"=COUNTIF({O},0)", fmt="#,##0")
put(ws, "A11", "Mean loan amount ($)"); put(ws, "B11", f"=AVERAGEIF({O},1,{C_})", fmt="#,##0.00"); put(ws, "C11", f"=AVERAGEIF({O},0,{C_})", fmt="#,##0.00")
put(ws, "A12", "Variance"); put(ws, "B12", f"=SUMPRODUCT(({O}=1)*({C_}-B11)^2)/(B10-1)", fmt="#,##0"); put(ws, "C12", f"=SUMPRODUCT(({O}=0)*({C_}-C11)^2)/(C10-1)", fmt="#,##0")
put(ws, "A13", "F-test ratio (larger / smaller variance)"); put(ws, "B13", "=MAX(B12,C12)/MIN(B12,C12)", fmt="0.0000")
put(ws, "A14", "F-test p-value (two-tailed)"); put(ws, "B14", "=MIN(1,2*FDIST(B13,IF(B12>=C12,B10-1,C10-1),IF(B12>=C12,C10-1,B10-1)))", fmt="0.0000")
put(ws, "C14", '=IF(B14<$B$4,"Variances unequal -> use Welch (unequal) t-test","Variances similar -> pooled test also acceptable")')
put(ws, "A15", "t statistic"); put(ws, "B15", "=(B11-C11)/SQRT(B12/B10+C12/C10)", fmt="0.0000")
put(ws, "A16", "Degrees of freedom (Welch)"); put(ws, "B16", "=(B12/B10+C12/C10)^2/((B12/B10)^2/(B10-1)+(C12/C10)^2/(C10-1))", fmt="0.00")
put(ws, "A17", "t critical (two-tail)"); put(ws, "B17", "=TINV($B$4,B16)", fmt="0.0000")
put(ws, "A18", "P-value (two-tail)"); put(ws, "B18", "=TDIST(ABS(B15),B16,2)", fmt="0.0000")
put(ws, "A19", "Decision", B); put(ws, "B19", '=IF(B18<$B$4,"Reject H0","Fail to reject H0")', B)
put(ws, "A20", "Business decision", B)
put(ws, "B20", '=IF(B18<$B$4,"Loan size differs between defaulted and good loans: apply size-based limits / pricing.","No evidence loan size separates defaulters: do not use loan amount alone as a risk screen; look at grade and DTI instead.")')

# ---- Test 2: ANOVA
put(ws, "A23", "TEST 2: Single-factor ANOVA", B, fill=SUB); ws.merge_cells("A23:H23")
put(ws, "A24", "H0: mean interest rate is equal across credit grades A-E")
put(ws, "A25", "H1: at least one grade has a different mean interest rate")
header(ws, 26, ["Grade", "Count", "Sum", "Mean", "Variance"])
for k, g in enumerate("ABCDE"):
    r = 27 + k
    put(ws, f"A{r}", g)
    put(ws, f"B{r}", f'=COUNTIF({I_},A{r})', fmt="#,##0")
    put(ws, f"C{r}", f'=SUMIF({I_},A{r},{Hh})', fmt="#,##0.00")
    put(ws, f"D{r}", f"=C{r}/B{r}", fmt="0.0000")
    put(ws, f"E{r}", f'=SUMPRODUCT(({I_}=A{r})*({Hh}-D{r})^2)/(B{r}-1)', fmt="0.0000")
put(ws, "A32", "Grand mean"); put(ws, "B32", "=SUM(C27:C31)/SUM(B27:B31)", fmt="0.0000")
header(ws, 34, ["Source of Variation", "SS", "df", "MS", "F", "P-value", "F crit"])
put(ws, "A35", "Between Groups"); put(ws, "B35", "=SUMPRODUCT(B27:B31,(D27:D31-B32)^2)", fmt="#,##0.00"); put(ws, "C35", "=COUNT(B27:B31)-1")
put(ws, "A36", "Within Groups"); put(ws, "B36", "=SUMPRODUCT(B27:B31-1,E27:E31)", fmt="#,##0.00"); put(ws, "C36", "=SUM(B27:B31)-COUNT(B27:B31)")
put(ws, "A37", "Total"); put(ws, "B37", "=B35+B36", fmt="#,##0.00"); put(ws, "C37", "=C35+C36")
put(ws, "D35", "=B35/C35", fmt="#,##0.0000"); put(ws, "D36", "=B36/C36", fmt="#,##0.0000")
put(ws, "E35", "=D35/D36", fmt="#,##0.00"); put(ws, "F35", "=FDIST(E35,C35,C36)", fmt="0.0000E+00"); put(ws, "G35", "=FINV($B$4,C35,C36)", fmt="0.0000")
put(ws, "A38", "Decision", B); put(ws, "B38", '=IF(F35<$B$4,"Reject H0","Fail to reject H0")', B)
put(ws, "A39", "Business decision", B)
put(ws, "B39", '=IF(F35<$B$4,"Pricing differs significantly by grade: risk-based pricing is justified and the grade tiers are meaningful.","Grades do not separate pricing: review the grading model.")')

# ---- Test 3: Chi-square
purposes = sorted(cl.purpose.unique()); Pn = len(purposes); J_ = R("J")
put(ws, "A42", "TEST 3: Chi-square test of independence", B, fill=SUB); ws.merge_cells("A42:H42")
put(ws, "A43", "H0: loan purpose and default status are independent")
put(ws, "A44", "H1: default status depends on loan purpose")
header(ws, 45, ["Observed", "Not default (0)", "Default (1)", "Row total"])
for k, p in enumerate(purposes):
    r = 46 + k
    put(ws, f"A{r}", p)
    put(ws, f"B{r}", f'=COUNTIFS({J_},$A{r},{O},0)', fmt="#,##0"); put(ws, f"C{r}", f'=COUNTIFS({J_},$A{r},{O},1)', fmt="#,##0")
    put(ws, f"D{r}", f"=B{r}+C{r}", fmt="#,##0")
tr = 46 + Pn
put(ws, f"A{tr}", "Column total", B)
for col in "BCD": put(ws, f"{col}{tr}", f"=SUM({col}46:{col}{tr-1})", fmt="#,##0", bold=True)
er = tr + 2
header(ws, er, ["Expected", "Not default (0)", "Default (1)"])
for k in range(Pn):
    r = er + 1 + k; o = 46 + k
    put(ws, f"A{r}", f"=A{o}")
    put(ws, f"B{r}", f"=$D{o}*B${tr}/$D${tr}", fmt="#,##0.00"); put(ws, f"C{r}", f"=$D{o}*C${tr}/$D${tr}", fmt="#,##0.00")
e1, e2 = er + 1, er + Pn
s = e2 + 2
put(ws, f"A{s}", "Chi-square statistic"); put(ws, f"B{s}", f"=SUMPRODUCT((B46:C{tr-1}-B{e1}:C{e2})^2/B{e1}:C{e2})", fmt="0.0000")
put(ws, f"A{s+1}", "Degrees of freedom"); put(ws, f"B{s+1}", f"=({Pn}-1)*(2-1)")
put(ws, f"A{s+2}", "Chi-square critical"); put(ws, f"B{s+2}", f"=CHIINV($B$4,B{s+1})", fmt="0.0000")
put(ws, f"A{s+3}", "P-value"); put(ws, f"B{s+3}", f"=CHIDIST(B{s},B{s+1})", fmt="0.0000")
put(ws, f"A{s+4}", "P-value check (CHITEST)"); put(ws, f"B{s+4}", f"=CHITEST(B46:C{tr-1},B{e1}:C{e2})", fmt="0.0000")
put(ws, f"A{s+5}", "Decision", B); put(ws, f"B{s+5}", f'=IF(B{s+3}<$B$4,"Reject H0","Fail to reject H0")', B)
put(ws, f"A{s+6}", "Business decision", B)
put(ws, f"B{s+6}", f'=IF(B{s+3}<$B$4,"Default risk depends on loan purpose: set purpose-specific limits and pricing.","No evidence purpose changes default risk: a single pricing policy across purposes is defensible.")')
put(ws, f"A{s+7}", "Note: small expected counts (<5) weaken chi-square; merge rare purposes if that happens.", wrap=False)
CHI_ROW = s

# =================================== 5_Regression_Report ================================
ws = sheet("5_Regression_Report")
widths(ws, {"A": 30, "B": 16, "C": 16, "D": 14, "E": 14, "F": 16, "G": 40})
put(ws, "A1", "Regression:  int_rate ~ loan_amnt + annual_inc + dti + term_months + grade_score", TITLE)
put(ws, "A2", "Computed live with LINEST on 2_Cleaned_Data (identical to Data Analysis > Regression). Y = col H; X = cols C:G.", wrap=False)
LIN = f"LINEST({R('H')},'2_Cleaned_Data'!$C$2:$G${NC},TRUE,TRUE)"
put(ws, "A4", "Regression Statistics", B, fill=SUB); ws.merge_cells("A4:B4")
stats = [("Multiple R", f"=SQRT(B6)", "0.0000"), ("R Square", f"=INDEX({LIN},3,1)", "0.0000"),
         ("Adjusted R Square", f"=1-(1-B6)*(B9-1)/B10", "0.0000"), ("Standard Error", f"=INDEX({LIN},3,2)", "0.0000"),
         ("Observations", f"=COUNT({R('H')})", "#,##0")]
for k, (n, fx, fm) in enumerate(stats): put(ws, f"A{5+k}", n); put(ws, f"B{5+k}", fx, fmt=fm)
# rows: 5 MultipleR, 6 R2, 7 AdjR2, 8 SE, 9 Obs  -> fix adj reference
ws["B7"].value = "=1-(1-B6)*(B9-1)/B10"
put(ws, "A10", "Residual df"); put(ws, "B10", f"=INDEX({LIN},4,2)", fmt="0")
put(ws, "A11", "F statistic"); put(ws, "B11", f"=INDEX({LIN},4,1)", fmt="0.00")
put(ws, "A12", "Significance F"); put(ws, "B12", "=FDIST(B11,5,B10)", fmt="0.0000E+00")
header(ws, 14, ["Variable", "Coefficient", "Std Error", "t Stat", "P-value", "Significant? (5%)", "Interpretation"])
order = [("Intercept", 6), ("loan_amnt", 5), ("annual_inc", 4), ("dti", 3), ("term_months", 2), ("grade_score", 1)]
interp = {"Intercept": "Baseline rate when all predictors = 0",
          "loan_amnt": "Change in rate (pct pts) per extra $1 of loan",
          "annual_inc": "Change in rate (pct pts) per extra $1 of income",
          "dti": "Change in rate per +1 point of debt-to-income",
          "term_months": "Change in rate per extra month of term",
          "grade_score": "Change in rate per one-grade step (A=1 ... E=5)"}
for k, (n, ci) in enumerate(order):
    r = 15 + k
    put(ws, f"A{r}", n); put(ws, f"B{r}", f"=INDEX({LIN},1,{ci})", fmt="0.000000")
    put(ws, f"C{r}", f"=INDEX({LIN},2,{ci})", fmt="0.000000"); put(ws, f"D{r}", f"=B{r}/C{r}", fmt="0.00")
    put(ws, f"E{r}", f"=TDIST(ABS(D{r}),$B$10,2)", fmt="0.0000"); put(ws, f"F{r}", f'=IF(E{r}<0.05,"Yes","No")')
    put(ws, f"G{r}", interp[n])
put(ws, "A22", "Model equation", B)
put(ws, "A23", '="int_rate = "&TEXT(B15,"0.000")&" + "&TEXT(B16,"0.000000")&"*loan_amnt + "&TEXT(B17,"0.000000")&"*annual_inc + "&TEXT(B18,"0.000")&"*dti + "&TEXT(B19,"0.000")&"*term_months + "&TEXT(B20,"0.000")&"*grade_score"')
put(ws, "A25", "Interpretation (edit after reviewing numbers)", B)
put(ws, "A26", '="R-squared = "&TEXT(B6,"0.0%")&": the predictors explain this share of the variation in interest rate."')
put(ws, "A27", '="Significance F = "&TEXT(B12,"0.0000")&IF(B12<0.05," < 0.05: the model is significant overall."," >= 0.05: the model is not significant overall.")')
put(ws, "A28", '="Grade step effect: each one-grade step changes the rate by "&TEXT(B20,"0.00")&" pct points, holding other variables constant (p = "&TEXT(E20,"0.0000")&")."')
put(ws, "A29", "Check multicollinearity (correlation matrix on the Python EDA notebook) and residual plots before presenting.")

# =================================== 6_What-if-Analysis =================================
ws = sheet("6_What-if-Analysis")
widths(ws, {"A": 36, "B": 16, "C": 16, "D": 16, "E": 16, "F": 16, "G": 16, "H": 16, "I": 40})
put(ws, "A1", "What-if Analysis: unit profit model (annual basis, per loan, USD)", TITLE)
put(ws, "A2", "Blue = input assumption (yellow = key lever). Margin = interest rate - default rate x LGD - operating cost.")
header(ws, 4, ["Assumption", "Value", "Note"])
inp = [("Loan amount (USD)", 1500, "#,##0", "Typical Cambodian digital-loan ticket (assumption)"),
       ("Interest rate (annual)", 0.14, "0.0%", "Lever for Goal Seek"),
       ("Default rate (annual)", 0.08, "0.0%", "Use your cleaned-data default rate as a reference"),
       ("Loss given default (LGD)", 0.60, "0.0%", "Assumption: share of defaulted balance not recovered"),
       ("Operating cost (% of loan)", 0.03, "0.0%", "Assumption: servicing + acquisition cost")]
for k, (n, v, fm, note) in enumerate(inp):
    put(ws, f"A{5+k}", n); put(ws, f"B{5+k}", v, BLUE, fm, YEL if k in (1, 2) else None); put(ws, f"C{5+k}", note)
put(ws, "A11", "Interest income ($)"); put(ws, "B11", "=B5*B6", fmt="$#,##0;($#,##0);-")
put(ws, "A12", "Expected credit loss ($)"); put(ws, "B12", "=B5*B7*B8", fmt="$#,##0;($#,##0);-")
put(ws, "A13", "Operating cost ($)"); put(ws, "B13", "=B5*B9", fmt="$#,##0;($#,##0);-")
put(ws, "A14", "Profit ($)", B); put(ws, "B14", "=B11-B12-B13", fmt="$#,##0;($#,##0);-", bold=True)
put(ws, "A15", "Profit margin (% of loan)", B); put(ws, "B15", "=B14/B5", fmt="0.0%;(0.0%);-", bold=True)

put(ws, "A18", "1) GOAL SEEK RECORD", B, fill=SUB); ws.merge_cells("A18:I18")
put(ws, "A19", "Target margin"); put(ws, "B19", 0.12, BLUE, "0.0%", YEL)
put(ws, "A20", "Goal Seek: Set cell B15 to value 0.12 by changing cell B6")
put(ws, "A21", "Solved interest rate (result)"); put(ws, "B21", round((0.12 + 0.08 * 0.6 + 0.03), 6), BLUE, "0.00%")
put(ws, "C21", "Hardcoded result of Goal Seek; re-run if assumptions change")
put(ws, "A22", "Margin at solved rate (verification)"); put(ws, "B22", "=B21-B7*B8-B9", fmt="0.00%")
put(ws, "A23", "Difference vs target"); put(ws, "B23", "=B22-B19", fmt="0.0000%")
put(ws, "A24", "Business meaning: the lender must price at or above this rate to earn the target margin.")

put(ws, "A27", "2) SCENARIO SUMMARY", B, fill=SUB); ws.merge_cells("A27:I27")
header(ws, 28, ["Metric", "Best case", "Base case", "Worst case"])
sc = [("Interest rate", [0.16, 0.14, 0.12], "0.0%"), ("Default rate", [0.04, 0.08, 0.14], "0.0%"),
      ("Operating cost %", [0.025, 0.03, 0.04], "0.0%")]
for k, (n, vals, fm) in enumerate(sc):
    put(ws, f"A{29+k}", n)
    for j, v in enumerate(vals): put(ws, f"{'BCD'[j]}{29+k}", v, BLUE, fm)
put(ws, "A32", "Profit per loan ($)", B); put(ws, "A33", "Profit margin", B)
for col in "BCD":
    put(ws, f"{col}32", f"=$B$5*({col}29-{col}30*$B$8-{col}31)", fmt="$#,##0;($#,##0);-", bold=True)
    put(ws, f"{col}33", f"={col}32/$B$5", fmt="0.0%;(0.0%);-", bold=True)
put(ws, "A34", "Scenario Manager equivalent: Data > What-If > Scenario Manager; changing cells B6, B7, B9.")

put(ws, "A37", "3) TWO-VARIABLE DATA TABLE: profit per loan ($) vs interest rate (rows) and default rate (columns)", B, fill=SUB); ws.merge_cells("A37:I37")
put(ws, "A38", "Rows = interest rate; columns = default rate. Each cell = $B$5*(rate - default*$B$8 - $B$9). Same result as Data > What-If > Data Table.")
drs = [0.02, 0.05, 0.08, 0.11, 0.14, 0.17, 0.20]; rts = [0.08, 0.10, 0.12, 0.14, 0.16, 0.18, 0.20, 0.22, 0.24]
put(ws, "A39", "Rate \\ Default", B, fill=SUB)
for j, d in enumerate(drs): put(ws, f"{L(2+j)}39", d, BLUE, "0%", SUB, bold=True)
for i, rt in enumerate(rts):
    r = 40 + i; put(ws, f"A{r}", rt, BLUE, "0%", SUB, bold=True)
    for j in range(len(drs)):
        col = L(2 + j)
        put(ws, f"{col}{r}", f"=$B$5*($A{r}-{col}$39*$B$8-$B$9)", fmt="$#,##0;($#,##0);-", border=True)
rng_grid = f"B40:{L(1+len(drs))}{39+len(rts)}"
ws.conditional_formatting.add(rng_grid, CellIsRule(operator="lessThan", formula=["0"], fill=PatternFill("solid", bgColor="F8CBAD")))
ws.conditional_formatting.add(rng_grid, CellIsRule(operator="greaterThanOrEqual", formula=["0"], fill=PatternFill("solid", bgColor="C6E0B4")))
be = 40 + len(rts)
put(ws, f"A{be}", "Break-even rate", B)
for j in range(len(drs)):
    col = L(2 + j); put(ws, f"{col}{be}", f"={col}39*$B$8+$B$9", fmt="0.0%", bold=True)
put(ws, f"A{be+1}", "Break-even frontier: below the break-even rate (red cells) the lender loses money at that default level.")

# =================================== 7_Solver_Optimization ==============================
g = cl.groupby("grade").agg(n=("loan_id", "count"), rate=("int_rate", "mean"), dr=("is_default", "mean"))
LGD, OPEX, BUD, MAXS, MINS = 0.60, 0.03, 100_000, 0.35, 0.05
net = g.rate.values / 100 - g.dr.values * LGD - OPEX
def solve(cap):
    A_ub = [g.dr.values] if cap is not None else None; b_ub = [cap] if cap is not None else None
    return linprog(-net, A_ub=A_ub, b_ub=b_ub, A_eq=[np.ones(5)], b_eq=[1], bounds=[(MINS, MAXS)] * 5, method="highs")
free = solve(None); wdr_free = float(g.dr.values @ free.x)
CAP = round(wdr_free - 0.01, 3)
sol = solve(CAP); alloc = np.round(sol.x * BUD, 2); alloc[-1] = round(BUD - alloc[:-1].sum(), 2)
print("net returns", net.round(4), "free wdr", round(wdr_free, 4), "CAP", CAP, "alloc", alloc, sol.status)

ws = sheet("7_Solver_Optimization")
widths(ws, {"A": 34, "B": 12, "C": 12, "D": 14, "E": 14, "F": 18, "G": 12, "H": 18})
put(ws, "A1", "Solver: allocate the lending budget across credit grades", TITLE)
put(ws, "A2", "Blue = input. Yellow F12:F16 = decision variables (Solver 'By Changing'). Objective = F18 (maximize).")
header(ws, 4, ["Assumption", "Value", "Note"])
put(ws, "A5", "Total budget (USD)"); put(ws, "B5", BUD, BLUE, "$#,##0", YEL)
put(ws, "A6", "Max share per grade"); put(ws, "B6", MAXS, BLUE, "0%", YEL)
put(ws, "A7", "Min share per grade"); put(ws, "B7", MINS, BLUE, "0%", YEL); put(ws, "C7", "Diversification floor (assumption)")
put(ws, "A8", "Max weighted default rate"); put(ws, "B8", CAP, BLUE, "0.0%", YEL); put(ws, "C8", "Risk appetite cap (assumption)")
put(ws, "A9", "LGD (from What-if sheet)"); put(ws, "B9", "='6_What-if-Analysis'!B8", GRN, "0%")
put(ws, "A10", "Operating cost (from What-if sheet)"); put(ws, "B10", "='6_What-if-Analysis'!B9", GRN, "0.0%")
header(ws, 11, ["Grade", "Loans", "Avg rate %", "Default rate", "Net return", "Allocation ($)", "Share", "Expected profit ($)"])
for k, gr in enumerate("ABCDE"):
    r = 12 + k
    put(ws, f"A{r}", gr)
    put(ws, f"B{r}", f"=COUNTIF({I_},A{r})", fmt="#,##0")
    put(ws, f"C{r}", f"=AVERAGEIF({I_},A{r},{Hh})", fmt="0.00")
    put(ws, f"D{r}", f"=AVERAGEIF({I_},A{r},{O})", fmt="0.0%")
    put(ws, f"E{r}", f"=C{r}/100-D{r}*$B$9-$B$10", fmt="0.00%")
    put(ws, f"F{r}", float(alloc[k]), BLUE, "$#,##0", YEL)
    put(ws, f"G{r}", f"=F{r}/$B$5", fmt="0.0%")
    put(ws, f"H{r}", f"=F{r}*E{r}", fmt="$#,##0;($#,##0);-")
put(ws, "A17", "Total", B); put(ws, "F17", "=SUM(F12:F16)", fmt="$#,##0", bold=True); put(ws, "G17", "=SUM(G12:G16)", fmt="0.0%", bold=True)
put(ws, "A18", "OBJECTIVE: total expected profit ($)", B); put(ws, "F18", "=SUMPRODUCT(F12:F16,E12:E16)", fmt="$#,##0", bold=True, fill=YEL)
header(ws, 20, ["Constraint check", "Value", "Limit", "Slack", "Status"])
put(ws, "A21", "Total allocation = budget"); put(ws, "B21", "=F17", fmt="$#,##0"); put(ws, "C21", "=B5", fmt="$#,##0"); put(ws, "D21", "=C21-B21", fmt="$#,##0.00"); put(ws, "E21", '=IF(ABS(D21)<0.05,"OK (binding)","VIOLATED")')
put(ws, "A22", "Weighted default rate <= cap"); put(ws, "B22", "=SUMPRODUCT(F12:F16,D12:D16)/F17", fmt="0.00%"); put(ws, "C22", "=B8", fmt="0.00%"); put(ws, "D22", "=C22-B22", fmt="0.000%"); put(ws, "E22", '=IF(D22<-0.00001,"VIOLATED",IF(D22<0.0001,"OK (binding)","OK"))')
put(ws, "A23", "Largest grade share <= max"); put(ws, "B23", "=MAX(G12:G16)", fmt="0.0%"); put(ws, "C23", "=B6", fmt="0.0%"); put(ws, "D23", "=C23-B23", fmt="0.000%"); put(ws, "E23", '=IF(D23<-0.00001,"VIOLATED",IF(D23<0.0001,"OK (binding)","OK"))')
put(ws, "A24", "Smallest grade share >= min"); put(ws, "B24", "=MIN(G12:G16)", fmt="0.0%"); put(ws, "C24", "=B7", fmt="0.0%"); put(ws, "D24", "=B24-C24", fmt="0.000%"); put(ws, "E24", '=IF(D24<-0.00001,"VIOLATED",IF(D24<0.0001,"OK (binding)","OK"))')
put(ws, "A26", "Solver parameters (Data > Solver)", B, fill=SUB); ws.merge_cells("A26:H26")
for k, t in enumerate(["Set Objective: $F$18      To: Max",
                       "By Changing Variable Cells: $F$12:$F$16",
                       "Constraints:  $F$17 = $B$5   |   $G$12:$G$16 <= $B$6   |   $G$12:$G$16 >= $B$7   |   $B$22 <= $B$8",
                       "Make unconstrained variables non-negative: checked   |   Method: Simplex LP",
                       "The yellow allocation cells already hold the optimal solution (computed with a linear-programming solver). Re-run Solver after any assumption change and save the Answer Report."]):
    put(ws, f"A{27+k}", t)
put(ws, "A33", "Interpretation", B)
put(ws, "A34", '="The optimum earns "&TEXT(F18,"$#,##0")&" expected profit ("&TEXT(F18/B5,"0.0%")&" of budget)."')
put(ws, "A35", '="Binding constraints (slack ~ 0): "&IF(ABS(D22)<0.0001,"weighted default cap; ","")&IF(ABS(D23)<0.0001,"max grade share; ","")&IF(ABS(D24)<0.0001,"min grade share.","")')
put(ws, "A36", "Recommendation: move budget toward grades with the highest net return until the risk cap binds; relaxing the cap raises profit but increases default exposure.")

# =================================== 4_Dashboard ========================================
ws = sheet("4_Dashboard")
widths(ws, {"A": 16, "B": 14, "C": 16, "D": 12, "E": 12, "F": 3, "G": 22, "H": 10, "I": 12})
put(ws, "A1", "Digital Loan Dashboard (formula-driven summary)", TITLE)
put(ws, "A2", "Add Pivot Tables / Slicers / Timeline in Excel: Insert > PivotTable on 2_Cleaned_Data (cannot be generated by script); this sheet gives chart-ready tables.")
for k, (n, fx, fm) in enumerate([("Total loans", f"=COUNTA({R('A')})", "#,##0"), ("Total disbursed ($)", f"=SUM({R('C')})", "$#,##0"),
                                 ("Average ticket ($)", f"=AVERAGE({R('C')})", "$#,##0"), ("Average rate (%)", f"=AVERAGE({R('H')})", "0.00"),
                                 ("Default rate", f"=AVERAGE({R('O')})", "0.0%")]):
    put(ws, f"A{4+k}", n, B); put(ws, f"B{4+k}", fx, fmt=fm)
header(ws, 11, ["Grade", "Loans", "Disbursed ($)", "Avg rate %", "Default rate"])
for k, gr in enumerate("ABCDE"):
    r = 12 + k
    put(ws, f"A{r}", gr); put(ws, f"B{r}", f"=COUNTIF({I_},A{r})", fmt="#,##0")
    put(ws, f"C{r}", f"=SUMIF({I_},A{r},{C_})", fmt="$#,##0"); put(ws, f"D{r}", f"=AVERAGEIF({I_},A{r},{Hh})", fmt="0.00")
    put(ws, f"E{r}", f"=AVERAGEIF({I_},A{r},{O})", fmt="0.0%")
header(ws, 11, ["Purpose", "Loans", "Default rate"], col=7)
for k, p in enumerate(purposes):
    r = 12 + k
    put(ws, f"G{r}", p); put(ws, f"H{r}", f"=COUNTIF({J_},G{r})", fmt="#,##0"); put(ws, f"I{r}", f"=AVERAGEIF({J_},G{r},{O})", fmt="0.0%")
header(ws, 21, ["Month", "Disbursed ($)", "Loans", "MoM %", "YoY %"])
months = pd.period_range("2023-01", "2026-10", freq="M"); B_ = R("B")
for k in range(len(months)):
    r = 22 + k
    put(ws, f"A{r}", "=DATE(2023,1,1)" if k == 0 else f"=EDATE(A{r-1},1)", fmt="mmm-yy")
    put(ws, f"B{r}", f'=SUMIFS({C_},{B_},">="&A{r},{B_},"<"&EDATE(A{r},1))', fmt="$#,##0")
    put(ws, f"C{r}", f'=COUNTIFS({B_},">="&A{r},{B_},"<"&EDATE(A{r},1))', fmt="#,##0")
    put(ws, f"D{r}", f'=IFERROR(B{r}/B{r-1}-1,"")' if k >= 1 else "", fmt="0.0%")
    put(ws, f"E{r}", f'=IFERROR(B{r}/B{r-12}-1,"")' if k >= 12 else "", fmt="0.0%")
last_m = 21 + len(months)
def style_chart(ch, title, xt, yt):
    ch.title = title; ch.roundedCorners = False
    ch.x_axis.title = xt; ch.y_axis.title = yt
    ch.title.overlay = False; ch.x_axis.title.overlay = False; ch.y_axis.title.overlay = False
    if ch.legend is not None: ch.legend.overlay = False
    ch.x_axis.delete = False; ch.y_axis.delete = False; ch.height = 7.5; ch.width = 16
lc = LineChart(); lc.add_data(Reference(ws, min_col=2, min_row=21, max_row=last_m), titles_from_data=True)
lc.set_categories(Reference(ws, min_col=1, min_row=22, max_row=last_m)); lc.x_axis.number_format = "mmm-yy"
style_chart(lc, "Monthly disbursement ($)", "Month", "$"); lc.legend = None; ws.add_chart(lc, "K3")
bc = BarChart(); bc.type = "col"; bc.add_data(Reference(ws, min_col=5, min_row=11, max_row=16), titles_from_data=True)
bc.set_categories(Reference(ws, min_col=1, min_row=12, max_row=16)); style_chart(bc, "Default rate by grade", "Grade", "Default rate"); bc.legend = None
bc.y_axis.number_format = "0%"; ws.add_chart(bc, "K19")
bp = BarChart(); bp.type = "bar"; bp.add_data(Reference(ws, min_col=9, min_row=11, max_row=11 + Pn), titles_from_data=True)
bp.set_categories(Reference(ws, min_col=7, min_row=12, max_row=11 + Pn)); style_chart(bp, "Default rate by purpose", "Purpose", "Default rate"); bp.legend = None
bp.y_axis.number_format = "0%"; ws.add_chart(bp, "K35")

# =================================== 8_Audit_Log ========================================
ws = sheet("8_Audit_Log")
widths(ws, {"A": 22, "B": 44, "C": 16, "D": 40, "E": 16, "F": 52, "G": 18})
put(ws, "A1", "Data Cleaning Audit Log", TITLE)
put(ws, "A2", "Cleaning workflow: Option B (Python, notebooks/01_cleaning.ipynb). Counts in blue come from data/clean/audit_metrics.json; metrics in section D are live formulas.")
r0 = 4
put(ws, f"A{r0}", "A. DATA DICTIONARY", B, fill=SUB); ws.merge_cells(f"A{r0}:G{r0}")
header(ws, r0 + 1, ["Column", "Description", "Type", "Allowed values / rule", "Origin"])
dd = [("loan_id", "Unique loan identifier", "Integer", "Unique, not null", "Source"),
      ("issue_date", "Date loan was issued", "Date", "2023-01-01 to today", "Source (parsed)"),
      ("loan_amnt", "Principal disbursed (USD)", "Number", "50 - 10,000", "Source"),
      ("annual_inc", "Borrower annual income (USD)", "Number", ">= 1,200, winsorized at IQR fence", "Source (imputed/capped)"),
      ("dti", "Debt-to-income ratio (%)", "Number", "0 - 100", "Source"),
      ("term_months", "Loan term in months", "Integer", "3, 6, 12 or 24", "Derived from term"),
      ("grade_score", "Credit grade as number", "Integer", "A=1 ... E=5", "Derived from grade"),
      ("int_rate", "Annual interest rate (%)", "Number", "> 0", "Source"),
      ("grade", "Credit grade", "Text", "A, B, C, D, E", "Source"),
      ("purpose", "Loan purpose", "Text", "Standard Title Case label", "Source (standardized)"),
      ("emp_length", "Years employed", "Number", "0 - 10", "Source (imputed)"),
      ("home_ownership", "Housing status", "Text", "RENT / MORTGAGE / OWN", "Source"),
      ("province", "Borrower province (Cambodia)", "Text", "One of 10 provinces / Phnom Penh", "Source"),
      ("loan_status", "Repayment status", "Text", "Fully Paid, Current, Late, Charged Off, Default", "Source"),
      ("is_default", "1 if Charged Off or Default", "Binary", "0 / 1", "Derived"),
      ("income_missing_flag", "1 if income was missing before imputation", "Binary", "0 / 1", "Derived"),
      ("income_outlier_flag", "1 if income outside IQR fences before capping", "Binary", "0 / 1", "Derived"),
      ("R:Y (green headers)", "Formula-driven quality checks (6 dimensions) + Income_Band", "Formula", "See transformation log", "Excel formulas")]
for k, row in enumerate(dd):
    for j, v in enumerate(row): put(ws, f"{L(1+j)}{r0+2+k}", v, border=True)
r1 = r0 + 2 + len(dd) + 2
put(ws, f"A{r1}", "B. DEFECT REGISTER (mapped to the 6 quality dimensions)", B, fill=SUB); ws.merge_cells(f"A{r1}:G{r1}")
header(ws, r1 + 1, ["Defect ID / Dimension", "Defect found", "Column", "Rule / detection", "Count found", "Treatment"])
dfx = [("D1  Completeness", "Missing annual income", "annual_inc", "blank cell", au["missing_income_before"], "Flag, then impute with grade-level median"),
       ("D2  Completeness", "Missing employment length", "emp_length", "blank cell", au["missing_emp_before"], "Flag, then impute with median"),
       ("D3  Uniqueness", "Duplicate loan records", "loan_id", "duplicated loan_id", au["duplicates_removed"], "Drop duplicates, keep first"),
       ("D4  Validity", "Loan amount < 50 or > 10,000 USD", "loan_amnt", "business rule", au["invalid_amount_removed"], "Remove rows"),
       ("D5  Validity", "DTI outside 0-100", "dti", "business rule", au["invalid_dti_removed"], "Remove rows"),
       ("D6  Accuracy", "Income outliers (IQR 1.5x)", "annual_inc", "Q1-1.5*IQR / Q3+1.5*IQR", au["income_outliers_flagged"], "Flag, winsorize at fences"),
       ("D7  Consistency", "Purpose label variants (case, spaces, underscores)", "purpose", "distinct raw labels", au["purpose_variants_before"], "strip + lower + Title Case -> 6 labels"),
       ("D8  Consistency", "Non-ISO date strings (dd/mm/yyyy)", "issue_date", "regex ^YYYY-MM-DD$", au["non_iso_dates_before"], "Parse both formats to datetime"),
       ("D9  Timeliness", "Dates outside 2023-01-01 .. today", "issue_date", "window check", au["out_of_window_removed"], "Remove rows")]
for k, row in enumerate(dfx):
    for j, v in enumerate(row): put(ws, f"{L(1+j)}{r1+2+k}", v, BLUE if j == 4 else BLK, border=True)
r2 = r1 + 2 + len(dfx) + 2
put(ws, f"A{r2}", "C. TRANSFORMATION LOG (Python / Excel logic)", B, fill=SUB); ws.merge_cells(f"A{r2}:G{r2}")
header(ws, r2 + 1, ["Step / Dimension", "Python logic", "", "Excel verification formula"])
tl = [("1 Consistency", 'df.purpose.str.strip().str.lower().str.replace("_"," ").str.title()', '=EXACT(J2,PROPER(TRIM(CLEAN(J2))))'),
      ("2 Consistency", 'parse_date: try %Y-%m-%d then %d/%m/%Y', '=ISNUMBER(B2)'),
      ("3 Uniqueness", 'df.drop_duplicates(subset="loan_id")', '=COUNTIF($A$2:$A$n,A2)=1'),
      ("4 Validity", 'df[df.loan_amnt.between(50,10000) & df.dti.between(0,100)]', '=IF(AND(C2>0,C2<=40000),"Valid","Invalid")'),
      ("5 Timeliness", 'df[df.issue_date.between("2023-01-01", today)]', '=IF(AND(B2>=DATE(2023,1,1),B2<=TODAY()),"OK","Out")'),
      ("6 Completeness", 'fillna(groupby("grade").annual_inc.transform("median"))', '=COUNTBLANK(A2:Q2)=0'),
      ("7 Accuracy", 'IQR fences -> flag -> clip()', '=IF(C2>10*D2,"Check","OK")')]
for k, (a, b_, c) in enumerate(tl):
    put(ws, f"A{r2+2+k}", a, border=True); put(ws, f"B{r2+2+k}", b_, border=True); put(ws, f"D{r2+2+k}", "'" + c if False else c.replace("=", "", 1) if False else c, border=True)
    ws[f"D{r2+2+k}"].value = "'" + c if False else c
    ws[f"D{r2+2+k}"].data_type = "s"
r3 = r2 + 2 + len(tl) + 2
put(ws, f"A{r3}", "D. BEFORE / AFTER VERIFICATION METRICS", B, fill=SUB); ws.merge_cells(f"A{r3}:G{r3}")
header(ws, r3 + 1, ["Metric", "Definition", "Before (raw)", "", "After (clean)", "Result"])
RW = lambda c: f"'1_Raw_Data'!${c}$2:${c}${NR}"
bm = [("Row count", "Records in sheet", f"=COUNTA({RW('A')})", f"=COUNTA({R('A')})", "#,##0"),
      ("Blank cells", "Empty cells in data columns", f"=COUNTBLANK('1_Raw_Data'!$A$2:$M${NR})", f"=COUNTBLANK('2_Cleaned_Data'!$A$2:$Q${NC})", "#,##0"),
      ("Duplicate records", "Rows minus distinct loan_id", f"=COUNTA({RW('A')})-SUMPRODUCT(1/COUNTIF({RW('A')},{RW('A')}))", f"=COUNTA({R('A')})-SUMPRODUCT(1/COUNTIF({R('A')},{R('A')}))", "#,##0"),
      ("Invalid loan amounts", "<=0 or >10,000", f'=COUNTIF({RW("C")},"<=0")+COUNTIF({RW("C")},">10000")', f'=COUNTIF({R("R")},"Invalid")', "#,##0"),
      ("Invalid DTI", "<0 or >100", f'=COUNTIF({RW("K")},"<0")+COUNTIF({RW("K")},">100")', f'=COUNTIF({R("S")},"Invalid")', "#,##0"),
      ("Inconsistent purpose labels", "Raw: not in lowercase_underscore form; Clean: not Title Case", f'=SUMPRODUCT(--NOT(EXACT({RW("G")},SUBSTITUTE(LOWER(TRIM({RW("G")}))," ","_"))))', f'=COUNTIF({R("V")},"Fix")', "#,##0"),
      ("Non-ISO / non-date values", "Raw: text date without '-' at pos 5; Clean: not numeric", f'=SUMPRODUCT(--(MID({RW("B")},5,1)<>"-"))', f"=SUMPRODUCT(--NOT(ISNUMBER({R('B')})))", "#,##0"),
      ("Out-of-window dates", "Outside 2023-01-01..today", au["out_of_window_removed"], f'=COUNTIF({R("U")},"Out")', "#,##0")]
for k, (m, d, bf, af, fm) in enumerate(bm):
    r = r3 + 2 + k
    put(ws, f"A{r}", m, border=True); put(ws, f"B{r}", d, border=True)
    put(ws, f"C{r}", bf, BLUE if isinstance(bf, int) else BLK, fm, border=True)
    put(ws, f"E{r}", af, BLK, fm, border=True)
    put(ws, f"F{r}", f'=IF(E{r}=0,"Fixed (0 remaining)",IF(E{r}<C{r},"Improved","Check"))' if m != "Row count" else f'="Removed "&TEXT(C{r}-E{r},"0")&" invalid/duplicate rows"', border=True)
rr = r3 + 2 + len(bm)
put(ws, f"A{rr+1}", "Note: raw out-of-window count (blue) comes from the Python notebook because raw dates are text.")

order_names = ["1_Raw_Data", "2_Cleaned_Data", "3_Hypothesis_Testing", "4_Dashboard", "5_Regression_Report",
               "6_What-if-Analysis", "7_Solver_Optimization", "8_Audit_Log"]
wb._sheets = [wb[n] for n in order_names]
wb.save("Digital_Loan_Analysis.xlsx");
print("saved")
