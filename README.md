# DesiDollar

DesiDollar is a Streamlit loan calculator for global Indians who earn in foreign
currencies and hold INR-denominated home loans. It estimates how forex movement
changes the foreign-currency cost of loan interest and EMI cash flows.

## Run Locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

The app runs at `http://localhost:8501` by default.

## Test

```bash
python3 -m pytest
```

## Project Structure

- `app.py` - Streamlit UI and session-state workflow.
- `calculations.py` - Pure calculation and export helpers.
- `tests/` - Unit tests for the calculation layer.

## Financial Assumptions

- Loan amounts are entered in INR.
- Forex rates are INR per one unit of the selected earning currency.
- EMI uses monthly compounding.
- Effective interest rate is estimated as `nominal_rate * original_fx / current_fx`.
- Total EMI savings compare each EMI converted at original and current forex rates.

This calculator is educational and should not be treated as financial advice.
