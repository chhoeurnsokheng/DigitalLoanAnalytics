# %% [markdown]
# # 03 - Hypothesis tests (cross-check of Excel sheet `3_Hypothesis_Testing`)
# alpha = 0.05. Results should match the Excel workbook.

# %%
import pandas as pd, numpy as np
from scipy import stats
df = pd.read_csv("../data/clean/loans_clean.csv")
ALPHA = 0.05
def decide(p): return "Reject H0" if p < ALPHA else "Fail to reject H0"

# %% [markdown]
# ## Test 1 - Welch t-test: loan amount, defaulted vs not defaulted
# H0: equal means. H1: means differ.

# %%
a, b = df[df.is_default == 1].loan_amnt, df[df.is_default == 0].loan_amnt
print("Levene (equal variance?):", stats.levene(a, b))
t = stats.ttest_ind(a, b, equal_var=False)
print(f"t = {t.statistic:.4f}, df = {t.df:.1f}, p = {t.pvalue:.4f} -> {decide(t.pvalue)}")

# %% [markdown]
# ## Test 2 - One-way ANOVA: interest rate across grades A-E
# H0: all grade means equal. H1: at least one differs.

# %%
groups = [df[df.grade == g].int_rate for g in "ABCDE"]
f = stats.f_oneway(*groups)
print(f"F = {f.statistic:.2f}, p = {f.pvalue:.4g} -> {decide(f.pvalue)}")
print(df.groupby("grade").int_rate.agg(["count", "mean", "std"]).round(3))

# %% [markdown]
# ## Test 3 - Chi-square test of independence: purpose vs default
# H0: independent. H1: dependent.

# %%
ct = pd.crosstab(df.purpose, df.is_default)
chi2, p, dof, exp = stats.chi2_contingency(ct)
print(ct); print(f"chi2 = {chi2:.4f}, df = {dof}, p = {p:.4f} -> {decide(p)}")
print("Min expected count:", exp.min().round(2), "(should be >= 5)")

# %% [markdown]
# ## Extra - default rate by DTI band (extra evidence for the business story)

# %%
df["dti_band"] = pd.cut(df.dti, [0, 15, 25, 100], labels=["low", "mid", "high"])
ct2 = pd.crosstab(df.dti_band, df.is_default); chi2, p, dof, _ = stats.chi2_contingency(ct2)
print(df.groupby("dti_band", observed=True).is_default.mean().round(3)); print(f"chi2 p = {p:.4f} -> {decide(p)}")
