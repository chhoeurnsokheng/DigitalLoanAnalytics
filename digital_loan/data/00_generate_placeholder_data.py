"""
PLACEHOLDER DATA GENERATOR (Cambodia-based)  --  replace with your REAL dataset before submitting.

The capstone brief requires data from authentic sources. This script creates a realistic but SYNTHETIC,
deliberately messy stand-in for a Cambodian digital-lending portfolio so the whole pipeline
(cleaning -> Excel -> SQL -> Power BI -> ML) runs end to end:
  * amounts in USD (Cambodia is heavily dollarised), small-ticket loans of $100-$10,000
  * 10 provinces incl. Phnom Penh, short digital-loan terms (3/6/12/24 months)
  * local purposes: agriculture, small business, motorbike, education, medical ...
Swap data/raw/loans_raw.csv with your real extract (same column names) and re-run everything.
"""
import numpy as np, pandas as pd
rng = np.random.default_rng(42)
N = 2000

grades = np.array(list("ABCDE"))                      # internal credit-score tiers
grade = rng.choice(grades, N, p=[.22, .30, .25, .15, .08])
gidx = pd.Series(grade).map({g: i for i, g in enumerate(grades)}).values

term = rng.choice([3, 6, 12, 24], N, p=[.25, .35, .30, .10])
base_rate = np.array([12.0, 16.0, 20.0, 25.0, 30.0])[gidx] + 0.08 * term + rng.normal(0, 1.0, N)   # % per year
loan = np.clip(rng.lognormal(7.1, .7, N), 100, 10000).round(-1)                                    # USD
inc = np.clip(rng.lognormal(8.5, .55, N), 1200, 40000).round(-2)                                   # USD per year
dti = np.clip(rng.normal(16, 7, N) + gidx * 1.5, 1, 45).round(2)
purposes = ["agriculture", "small_business", "personal_consumption", "home_improvement", "education", "medical", "motorbike_vehicle"]
purpose = rng.choice(purposes, N, p=[.22, .28, .18, .10, .08, .08, .06])
emp = rng.integers(0, 11, N).astype(float)
home = rng.choice(["RENT", "OWN", "FAMILY"], N, p=[.30, .40, .30])
provinces = ["Phnom Penh", "Siem Reap", "Battambang", "Kampong Cham", "Kandal", "Sihanoukville",
             "Banteay Meanchey", "Takeo", "Kampot", "Prey Veng"]
province = rng.choice(provinces, N, p=[.30, .12, .12, .10, .10, .06, .06, .05, .05, .04])

start, end = pd.Timestamp("2023-01-01"), pd.Timestamp("2026-10-31")
days = (end - start).days
u = rng.beta(1.4, 1.0, N)  # growth in digital lending over time
dates = start + pd.to_timedelta((u * days).astype(int), unit="D")

logit = -3.3 + 0.45 * gidx + 0.035 * (dti - 16) + 0.0003 * (loan - 1500) - 0.00006 * (inc - 5000) \
        + np.where(purpose == "agriculture", .35, 0) + np.where(purpose == "small_business", .3, 0) \
        + np.where(purpose == "medical", .3, 0) + np.where(purpose == "motorbike_vehicle", -.2, 0) \
        + np.where(purpose == "education", -.3, 0)
p = 1 / (1 + np.exp(-logit))
dflt = rng.random(N) < p
status = np.where(dflt, rng.choice(["Charged Off", "Default"], N, p=[.8, .2]),
                  rng.choice(["Fully Paid", "Current", "Late (16-30 days)"], N, p=[.55, .40, .05]))

df = pd.DataFrame({
    "loan_id": np.arange(100001, 100001 + N), "issue_date": dates, "loan_amnt": loan,
    "term": [f"{t} months" for t in term], "int_rate": base_rate.round(2), "grade": grade,
    "purpose": purpose, "annual_inc": inc, "emp_length": emp, "home_ownership": home,
    "dti": dti, "loan_status": status, "province": province})

# ---- inject defects (one or more per quality dimension) ------------------------------
n = len(df)
df["purpose"] = [s.upper() if r < .08 else (" " + s + " " if r < .16 else s.replace("_", " ") if r < .30 else s)
                 for s, r in zip(df.purpose, rng.random(n))]                       # Consistency
df["issue_date"] = [d.strftime("%d/%m/%Y") if r < .12 else d.strftime("%Y-%m-%d")
                    for d, r in zip(df.issue_date, rng.random(n))]                  # Consistency
df.loc[rng.choice(n, 90, replace=False), "annual_inc"] = np.nan                     # Completeness
df.loc[rng.choice(n, 110, replace=False), "emp_length"] = np.nan
df.loc[rng.choice(n, 12, replace=False), "loan_amnt"] *= -1                         # Validity
df.loc[rng.choice(n, 10, replace=False), "dti"] = rng.integers(120, 400, 10)
idx = rng.choice(n, 8, replace=False); df.loc[idx, "annual_inc"] = rng.integers(150000, 600000, 8)   # Accuracy
idx = rng.choice(n, 6, replace=False); df.loc[idx, "annual_inc"] = rng.integers(100, 400, 6)
df.loc[rng.choice(n, 7, replace=False), "issue_date"] = "2027-06-15"                # Timeliness
df.loc[rng.choice(n, 5, replace=False), "issue_date"] = "2009-03-01"
dups = df.sample(30, random_state=1)                                                # Uniqueness
df = pd.concat([df, dups]).sample(frac=1, random_state=3).reset_index(drop=True)

df.to_csv("data/raw/loans_raw.csv", index=False)
print(df.shape)
