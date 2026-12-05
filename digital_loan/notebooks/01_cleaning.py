# %% [markdown]
# # 01 - Data Cleaning (Option B: Python) - Digital Loan Capstone
# Profiles the raw data, fixes defects across the **6 data-quality dimensions**, and writes
# `data/clean/loans_clean.csv` plus `data/clean/audit_metrics.json` (feeds the Excel audit log).

# %%
import json, numpy as np, pandas as pd
RAW = "../data/raw/loans_raw.csv"
raw = pd.read_csv(RAW)
df = raw.copy()
audit = {"rows_before": len(raw)}

# %% [markdown]
# ## 1. Profiling (the "before" snapshot)

# %%
print(raw.shape); print(raw.dtypes)
print(raw.isna().sum()[raw.isna().sum() > 0])
print("duplicate loan_id:", raw.loan_id.duplicated().sum())
print(raw.describe().T)

# %% [markdown]
# ## 2. Consistency - text labels and date formats

# %%
audit["purpose_variants_before"] = int(raw.purpose.nunique())
df["purpose"] = (df.purpose.str.strip().str.lower().str.replace("_", " ", regex=False).str.title())
audit["purpose_variants_after"] = int(df.purpose.nunique())

def parse_date(s):
    for fmt in ("%Y-%m-%d", "%d/%m/%Y"):
        try: return pd.to_datetime(s, format=fmt)
        except (ValueError, TypeError): pass
    return pd.NaT
audit["non_iso_dates_before"] = int((~raw.issue_date.astype(str).str.match(r"^\d{4}-\d{2}-\d{2}$")).sum())
df["issue_date"] = df.issue_date.map(parse_date)
df["term_months"] = df.term.str.extract(r"(\d+)").astype(int)
df["is_default"] = df.loan_status.isin(["Charged Off", "Default"]).astype(int)
df["grade_score"] = df.grade.map({g: i + 1 for i, g in enumerate("ABCDE")})

# %% [markdown]
# ## 3. Uniqueness

# %%
audit["duplicates_removed"] = int(df.loan_id.duplicated().sum())
df = df.drop_duplicates(subset="loan_id", keep="first")

# %% [markdown]
# ## 4. Validity - business rules

# %%
bad_amt = ~(df.loan_amnt.between(50, 10000))
bad_dti = ~df.dti.between(0, 100)
audit["invalid_amount_removed"] = int(bad_amt.sum())
audit["invalid_dti_removed"] = int((bad_dti & ~bad_amt).sum())
df = df[~bad_amt & ~bad_dti]

# %% [markdown]
# ## 5. Timeliness - keep the valid observation window

# %%
lo, hi = pd.Timestamp("2023-01-01"), pd.Timestamp("2026-12-05")   # today
out = ~df.issue_date.between(lo, hi)
audit["out_of_window_removed"] = int(out.sum())
df = df[~out]

# %% [markdown]
# ## 6. Completeness - flag then impute

# %%
audit["missing_income_before"] = int(raw.annual_inc.isna().sum())
audit["missing_emp_before"] = int(raw.emp_length.isna().sum())
df["income_missing_flag"] = df.annual_inc.isna().astype(int)
df["emp_missing_flag"] = df.emp_length.isna().astype(int)
df["annual_inc"] = df.annual_inc.fillna(df.groupby("grade").annual_inc.transform("median"))
df["emp_length"] = df.emp_length.fillna(df.emp_length.median())

# %% [markdown]
# ## 7. Accuracy - outliers and implausible ratios (flag, then winsorize)

# %%
q1, q3 = df.annual_inc.quantile([.25, .75]); iqr = q3 - q1
lo_b, hi_b = q1 - 1.5 * iqr, q3 + 1.5 * iqr
df["income_outlier_flag"] = (~df.annual_inc.between(lo_b, hi_b)).astype(int)
audit["income_outliers_flagged"] = int(df.income_outlier_flag.sum())
df["annual_inc"] = df.annual_inc.clip(lower=max(lo_b, 1200), upper=hi_b)   # winsorize
audit["loan_gt_10x_income"] = int((df.loan_amnt > 10 * df.annual_inc).sum())

# %% [markdown]
# ## 8. Export + verification ("after" snapshot)

# %%
cols = ["loan_id", "issue_date", "loan_amnt", "annual_inc", "dti", "term_months", "grade_score",
        "int_rate", "grade", "purpose", "emp_length", "home_ownership", "province", "loan_status",
        "is_default", "income_missing_flag", "income_outlier_flag"]
clean = df[cols].sort_values("issue_date").reset_index(drop=True)
clean["issue_date"] = clean.issue_date.dt.strftime("%Y-%m-%d")
audit.update(rows_after=len(clean), nulls_after=int(clean.isna().sum().sum()),
             dupes_after=int(clean.loan_id.duplicated().sum()),
             default_rate_after=round(float(clean.is_default.mean()), 4))
clean.to_csv("../data/clean/loans_clean.csv", index=False)
json.dump(audit, open("../data/clean/audit_metrics.json", "w"), indent=2)
print(json.dumps(audit, indent=2))
