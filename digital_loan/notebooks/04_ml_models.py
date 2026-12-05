# %% [markdown]
# # 04 - Machine-learning models (Scikit-Learn)
# 1. Logistic Regression and Decision Tree predict **default** (classification).
# 2. Linear Regression predicts **interest rate** and cross-checks the Excel regression sheet.

# %%
import pandas as pd, numpy as np, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.linear_model import LogisticRegression, LinearRegression
from sklearn.tree import DecisionTreeClassifier, export_text
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.metrics import (classification_report, roc_auc_score, confusion_matrix, ConfusionMatrixDisplay,
                             RocCurveDisplay, r2_score, mean_absolute_error)
FIG = "../docs/figures/"
df = pd.read_csv("../data/clean/loans_clean.csv")
print("Default rate:", round(df.is_default.mean(), 3), "(imbalanced -> use class_weight, F1, ROC-AUC)")

# %% [markdown]
# ## Features (no leakage: loan_status is excluded because it defines the target)

# %%
num = ["loan_amnt", "annual_inc", "dti", "term_months", "int_rate", "emp_length"]
X = pd.get_dummies(df[num + ["grade", "purpose", "home_ownership"]], drop_first=True)
y = df.is_default
Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

# %% [markdown]
# ## Model 1 - Logistic Regression

# %%
logit = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced")).fit(Xtr, ytr)
p_log = logit.predict_proba(Xte)[:, 1]
print(classification_report(yte, logit.predict(Xte), digits=3))
print("ROC-AUC:", round(roc_auc_score(yte, p_log), 3), "| 5-fold CV AUC:",
      cross_val_score(logit, X, y, cv=5, scoring="roc_auc").mean().round(3))
coef = pd.Series(logit[-1].coef_[0], index=X.columns).sort_values(key=abs, ascending=False)
print(coef.head(8).round(3))

# %% [markdown]
# ## Model 2 - Decision Tree (interpretable rules)

# %%
tree = DecisionTreeClassifier(max_depth=4, min_samples_leaf=30, class_weight="balanced", random_state=42).fit(Xtr, ytr)
p_tree = tree.predict_proba(Xte)[:, 1]
print(classification_report(yte, tree.predict(Xte), digits=3))
print("ROC-AUC:", round(roc_auc_score(yte, p_tree), 3))
imp = pd.Series(tree.feature_importances_, index=X.columns).sort_values(ascending=False)
print(imp.head(8).round(3)); print(export_text(tree, feature_names=list(X.columns), max_depth=2))

# %% [markdown]
# ## Evaluation plots

# %%
fig, ax = plt.subplots(1, 3, figsize=(16, 4.2))
RocCurveDisplay.from_predictions(yte, p_log, name="Logistic", ax=ax[0]); RocCurveDisplay.from_predictions(yte, p_tree, name="Tree", ax=ax[0])
ax[0].plot([0, 1], [0, 1], "k--", lw=.8); ax[0].set_title("ROC curves")
ConfusionMatrixDisplay(confusion_matrix(yte, logit.predict(Xte)), display_labels=["Paid", "Default"]).plot(ax=ax[1], colorbar=False); ax[1].set_title("Logistic - confusion matrix")
imp.head(8)[::-1].plot.barh(ax=ax[2], color="#1F4E78"); ax[2].set_title("Decision-tree feature importance")
plt.tight_layout(); plt.savefig(FIG + "ml_evaluation.png", dpi=130); plt.show()

# %% [markdown]
# ## Model 3 - Linear Regression on interest rate (cross-check Excel `5_Regression_Report`)

# %%
Xr = df[["loan_amnt", "annual_inc", "dti", "term_months", "grade_score"]]; yr = df.int_rate
Xtr_r, Xte_r, ytr_r, yte_r = train_test_split(Xr, yr, test_size=0.2, random_state=42)
lin = LinearRegression().fit(Xtr_r, ytr_r)
print("Test R2:", round(r2_score(yte_r, lin.predict(Xte_r)), 4), "| MAE:", round(mean_absolute_error(yte_r, lin.predict(Xte_r)), 3))
full = LinearRegression().fit(Xr, yr)
print("Full-data R2 (compare with Excel):", round(full.score(Xr, yr), 4))
print(pd.Series(full.coef_, index=Xr.columns).round(6), "| intercept", round(full.intercept_, 4))

# %% [markdown]
# ## Business interpretation
# * Compare the top logistic coefficients / tree importances with the dashboard: the same drivers
#   (grade, interest rate, DTI, loan size, purpose) should surface in all three views.
# * Accuracy alone is misleading with ~10% defaults; judge models on recall, F1 and ROC-AUC.
# * Use predicted default probability to set approval cut-offs and risk-based pricing.
