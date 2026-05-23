# DesiDollar

Smart loan calculator for global Indians (NRIs) who earn in foreign currencies (USD, GBP, etc.) and hold home loans in India. It quantifies the forex advantage — how currency appreciation effectively reduces the real cost of an INR-denominated loan when measured in the earner's home currency.

## Architecture

Single-file Streamlit app (`app.py`, ~600 lines). No database, no backend API — all state lives in `st.session_state` and resets per browser session.

### Key Sections of `app.py`

- **Lines 1–12**: Imports and Streamlit page config.
- **Lines 14–33**: Custom CSS injected via `st.markdown(unsafe_allow_html=True)`.
- **Lines 43–50**: Session state initialization (`loan_history`, `saved_scenarios`, `last_calc_hash`).
- **Lines 53–158**: Pure helper functions (no Streamlit calls):
  - `calculate_emi()` — standard EMI formula.
  - `generate_amortization_schedule()` — month-by-month breakdown with USD equivalents.
  - `calculate_breakeven_rate()` — forex rate needed for a target savings %.
  - `forex_sensitivity_analysis()` — scenarios from −15% to +30% FX change.
  - `export_to_excel()` — multi-sheet Excel export via openpyxl.
- **Lines 160–230**: Sidebar inputs (principal, rate, tenure, forex rates, currency presets).
- **Lines 232–290**: Calculation trigger and result storage.
- **Lines 291–606**: Five-tab result display (Overview, Amortization, Sensitivity, History, Export) plus footer.

## Tech Stack

- **Python 3** with **Streamlit** for the UI
- **pandas** / **numpy** for data manipulation
- **openpyxl** (optional, for Excel export)

## Running Locally

```bash
pip install streamlit pandas numpy openpyxl
streamlit run app.py
```

The app serves at `http://localhost:8501` by default.

## Core Concepts

- **Effective Interest Rate**: `nominal_rate * (original_fx / current_fx)`. When the dollar strengthens (current_fx > original_fx), the effective rate drops below the nominal rate.
- **Annual Savings (USD)**: Difference in annual interest cost measured at original vs. current forex rates.
- **Sensitivity Analysis**: Tabulates savings across a range of hypothetical forex movements (−15% to +30%).
- **Breakeven Rate**: `original_fx * (100 / (100 - target_savings_pct))`.

## Conventions

- All monetary inputs are in INR; USD equivalents are derived via forex rates.
- EMI formula uses monthly compounding: `P * r * (1+r)^n / ((1+r)^n - 1)`.
- Session-based calculation history (no persistence across page reloads).
- Currency presets are hardcoded (USD-INR: 83/90.5, GBP-INR: 105/115).

## When Modifying This Code

- Helper functions (lines 53–158) are pure and unit-testable — keep them that way.
- The sidebar and main content are tightly coupled via `st.session_state['results']`. If adding new outputs, store them in that dict.
- Custom CSS is minimal; Streamlit's built-in `st.metric` and `st.dataframe` handle most styling.
- The app currently has no tests. If adding tests, mock `st.session_state` or extract business logic into a separate module.
- Excel export depends on openpyxl; the app gracefully falls back with a warning if it's missing.
