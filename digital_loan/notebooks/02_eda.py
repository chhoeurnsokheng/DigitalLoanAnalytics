# %% [markdown]
# # 02 - Exploratory Data Analysis
# Visual findings that the Excel regression and the ML models later confirm.

# %%
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt, seaborn as sns
sns.set_theme(style="whitegrid")
df = pd.read_csv("../data/clean/loans_clean.csv", parse_dates=["issue_date"])
FIG = "../docs/figures/"
print(df.shape); df.describe().T.round(2)

# %% [markdown]
# ## Default rate by grade and purpose

# %%
fig, ax = plt.subplots(1, 2, figsize=(12, 4))
df.groupby("grade").is_default.mean().mul(100).plot.bar(ax=ax[0], color="#1F4E78", title="Default rate by grade (%)")
df.groupby("purpose").is_default.mean().mul(100).sort_values().plot.barh(ax=ax[1], color="#548235", title="Default rate by purpose (%)")
plt.tight_layout(); plt.savefig(FIG + "default_by_grade_purpose.png", dpi=130); plt.show()

# %% [markdown]
# ## Disbursement trend (supports the SQL MoM / YoY analysis)

# %%
m = df.set_index("issue_date").resample("MS").loan_amnt.sum()
ax = m.plot(figsize=(10, 3.5), color="#1F4E78", title="Monthly disbursement ($)")
plt.tight_layout(); plt.savefig(FIG + "monthly_disbursement.png", dpi=130); plt.show()
pd.DataFrame({"disbursed": m, "MoM_%": m.pct_change().mul(100).round(1), "YoY_%": m.pct_change(12).mul(100).round(1)}).tail(6)

# %% [markdown]
# ## Relationships: rate vs grade, DTI vs default, correlation

# %%
fig, ax = plt.subplots(1, 3, figsize=(15, 4))
sns.boxplot(data=df, x="grade", y="int_rate", order=list("ABCDE"), ax=ax[0]); ax[0].set_title("Interest rate by grade")
sns.boxplot(data=df, x="is_default", y="dti", ax=ax[1]); ax[1].set_title("DTI by default status")
sns.heatmap(df[["int_rate", "loan_amnt", "annual_inc", "dti", "term_months", "grade_score", "is_default"]].corr(),
            annot=True, fmt=".2f", cmap="Blues", ax=ax[2]); ax[2].set_title("Correlation matrix")
plt.tight_layout(); plt.savefig(FIG + "relationships.png", dpi=130); plt.show()

# %% [markdown]
# ## Multicollinearity check (VIF) for the regression predictors

# %%
X = df[["loan_amnt", "annual_inc", "dti", "term_months", "grade_score"]]
Xs = (X - X.mean()) / X.std()
vif = pd.Series(np.diag(np.linalg.inv(np.corrcoef(Xs.values.T))), index=X.columns, name="VIF").round(2)
print(vif, "\nVIF < 5 means multicollinearity is not a concern.")
