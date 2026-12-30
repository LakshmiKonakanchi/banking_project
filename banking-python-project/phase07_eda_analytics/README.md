# Phase 7 — EDA & Analytics

## Concept
Turning clean data into insight: descriptive statistics, distributions, correlation,
cohort/retention analysis, and risk analytics framing — the analytical thinking that
sits between "clean data" and "build a model."

## Banking use case
Answer real bank questions from the cleaned analytics tables: Which customer segments
generate the most transaction volume? What's the loan default rate by loan type and
province? Is there a monthly seasonality in ATM withdrawals? Which branches show
declining digital-adoption?

## Python implementation
See `solution/`:
- `descriptive.py` — `.describe()`, distribution plots (matplotlib/seaborn), skewness
- `cohort_analysis.py` — customer cohorts by `customer_since` month, monthly retention
  (active-transacting %) — a classic churn-adjacent analysis
- `risk_analytics.py` — default rate by loan_type/province, days-past-due distribution,
  concentration risk (top-N customers by exposure)
- `correlation.py` — correlation matrix between income, balance, transaction frequency,
  and default status — sanity-checking hypotheses before modeling (Phase 9)

## Exercises
1. Compute summary statistics and distribution plots for `transactions.amount` by
   channel; identify which channels have the heaviest right-tail (large outliers).
2. Build a cohort retention table: % of customers still transacting monthly, by
   signup month cohort, over the last 12 months.
3. Compute loan default rate by `loan_type` and `province`; visualize as a heatmap.
4. Find the correlation between `annual_income`, `account balance`, `days_past_due`;
   discuss any surprising (non-)correlations.
5. Identify the top 1% of customers by total exposure (loans + credit card balance)
   and quantify what % of total bank exposure they represent (concentration risk).

## Challenges (senior-level stretch)
- Build an automated EDA report generator (function that takes any DataFrame and
  produces a markdown/HTML summary of dtypes, missingness, distributions, correlations).
- Detect Simpson's-paradox-style traps: does an aggregate trend reverse when segmented
  by branch or province? Find (or construct) one example in this dataset and explain it.
- Quantify "risk concentration" formally (e.g. Herfindahl-Hirschman Index) on loan
  exposure by customer or province.

## Testing
`pytest phase07_eda_analytics -v` — tests that cohort table row/column sums reconcile
to raw customer counts; tests risk-analytics aggregates against a small hand-built
fixture with known expected default rate.

## Senior-level interview questions
1. **How do you decide a metric is "significant" vs noise in a business analysis, without
   running a formal test?** — sanity-check against sample size (small segments are
   noisy), compare to historical variance/baseline, and where it matters, back it with
   a simple significance test (e.g. proportions z-test) rather than eyeballing.
2. **What is Simpson's paradox, and why does it matter for cross-branch comparisons?**
   — an aggregate trend can reverse when data is split into subgroups, due to
   confounding group sizes/composition; always check whether a headline number holds
   within each segment before trusting it.
3. **How would you measure customer churn without a "churned" label in the data?**
   — define an operational proxy (e.g. no transactions in the trailing 90 days) and be
   explicit about the definition's limitations vs a true churn/attrition event.
4. **What's concentration risk, and how do you quantify it simply?** — risk of large
   losses from over-exposure to a small number of counterparties; quantify with
   top-N share of total exposure or an HHI-style concentration index.
5. **When doing EDA on a table with millions of rows, how do you keep it fast and
   interactive?** — sample for exploration (stratified if needed), push aggregations
   down to Postgres/Polars lazy rather than pulling everything into pandas first, and
   cache intermediate aggregates.
