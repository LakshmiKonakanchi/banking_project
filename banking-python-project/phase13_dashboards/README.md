# Phase 13 — Dashboards (Streamlit + Plotly)

## Concept
Turning analysis and models into something stakeholders can actually use: interactive
web dashboards with Streamlit, rich visualizations with Plotly, and basic UX
considerations (filters, caching, layout) for internal analytics tools.

## Banking use case
Build three dashboards a real bank team would use:
1. **Fraud Operations dashboard** — live-ish fraud alert queue, filterable by status/type,
   amount-disputed trend, case resolution time.
2. **Risk Analytics dashboard** — loan default rates by segment, portfolio exposure
   concentration, days-past-due distribution.
3. **Customer 360 dashboard** — pick a customer, see their accounts, transaction
   history, risk rating, and churn/fraud model scores in one view.

## Python implementation
See `solution/`:
- `fraud_dashboard.py` — Streamlit app querying Postgres directly, `st.cache_data` for
  expensive queries, Plotly time-series and bar charts, sidebar filters
- `risk_dashboard.py` — Plotly heatmap (default rate by province/loan_type), exposure
  concentration chart, drill-down table
- `customer_360.py` — a search box (customer_id or name), tabs for
  Accounts/Transactions/Risk/Model Scores, calling the Phase 10 scoring API live

## Exercises
1. Build the fraud dashboard's alert table with `st.dataframe` and sidebar filters
   (status, fraud_type, date range) that update the query, not just client-side filter.
2. Add `st.cache_data(ttl=300)` to the expensive aggregation query and demonstrate the
   speedup on rerun.
3. Build a Plotly heatmap of default rate by province × loan_type with a color scale
   and hover tooltips showing exact rates and sample sizes.
4. Build the Customer 360 view, calling the live scoring API (Phase 10) for the
   selected customer and displaying fraud/churn probability with a gauge chart.
5. Add a simple date-range filter shared across all charts on one dashboard page.

## Challenges (senior-level stretch)
- Add basic auth to the dashboards (Streamlit's `st.secrets` + a login gate) so they
  aren't fully public — a minimal but real internal-tool practice.
- Make the fraud dashboard "live" by auto-refreshing every N seconds
  (`st.autorefresh` or a manual refresh button) pulling latest alerts.
- Package one dashboard as a multi-page Streamlit app (`pages/` directory) with shared
  sidebar navigation instead of three separate scripts.

## Testing
Dashboards are lightly tested: extract pure functions (query builders, chart-data
transforms) out of the Streamlit script into testable modules, and unit-test those with
`pytest` — never try to unit-test Streamlit's rendering itself.

## Senior-level interview questions
1. **Why should query/transform logic live outside the Streamlit script itself?** —
   testability (pytest can't easily exercise a live Streamlit app), reusability (the
   same functions can back an API or notebook), and separation of concerns.
2. **How does `st.cache_data` work, and what's a risk of caching a DB query in a
   dashboard?** — caches function output keyed by input args/hash; risk is showing
   stale data past a real business need for freshness — always set an appropriate
   `ttl` for how current the number actually needs to be.
3. **When would Streamlit be the wrong tool, and you'd reach for a proper frontend
   framework instead?** — when you need fine-grained custom UI/UX, high concurrent
   external user traffic, or complex client-side state — Streamlit is best suited to
   internal tools and rapid analytics UIs, not customer-facing production apps.
4. **How do you avoid a dashboard silently querying the production OLTP database and
   slowing down real transactions?** — query a read replica or a dedicated
   analytics/reporting schema, not the primary transactional database.
5. **What's your approach to securing an internal dashboard containing sensitive
   customer data?** — authentication (even basic), role-based access if different
   viewers need different data scopes, and avoiding exposing raw PII where an
   aggregate or masked view suffices.
