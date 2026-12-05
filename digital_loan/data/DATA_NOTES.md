# Data notes: Cambodia-based digital loan dataset

**Status:** synthetic placeholder. The brief requires authentic data, so replace it before submission.

| Column | Cambodia-based meaning |
|---|---|
| loan_amnt | Loan principal in USD (Cambodia is heavily dollarised), range 50 - 10,000 |
| annual_inc | Borrower annual income in USD |
| term | 3, 6, 12 or 24 months (short digital-loan terms) |
| int_rate | Annual interest rate (%), rises with credit grade A to E |
| grade | Internal credit-score tier (A best, E riskiest) |
| purpose | agriculture, small business, personal consumption, home improvement, education, medical, motorbike/vehicle |
| home_ownership | RENT, OWN, FAMILY |
| province | Phnom Penh, Siem Reap, Battambang, Kampong Cham, Kandal, Sihanoukville, Banteay Meanchey, Takeo, Kampot, Prey Veng |
| dti | Debt-to-income ratio (%) |

## Ways to get authentic Cambodian data
1. **Survey (recommended for local authenticity):** Google Form for digital-loan users (app/wallet used, amount, purpose,
   repayment difficulty, income range, province), 150-300 responses, in Khmer and English.
2. **Public statistics:** National Bank of Cambodia reports, World Bank Global Findex (Cambodia), Cambodia Microfinance
   Association publications. These give context, not loan-level rows.
3. **Operational data:** a lender or MFI extract, anonymised with their written permission.

Map your columns to the names above (or edit `notebooks/01_cleaning.py`), then re-run the steps in README.md.
