from dataclasses import dataclass
import io

import pandas as pd


@dataclass(frozen=True)
class LoanInputs:
    principal: float
    annual_rate: float
    tenure_months: int
    original_forex: float
    current_forex: float
    currency_code: str = "USD"


@dataclass(frozen=True)
class LoanResults:
    inputs: LoanInputs
    annual_interest_inr: float
    cost_foreign_old: float
    cost_foreign_new: float
    annual_savings_foreign: float
    savings_pct: float
    effective_rate: float
    emi: float
    total_interest: float
    total_savings_foreign: float
    schedule_df: pd.DataFrame
    sensitivity_df: pd.DataFrame


def get_calculation_hash(inputs: LoanInputs) -> str:
    """Generate a stable key for the current input parameters."""
    return (
        f"{inputs.principal}_{inputs.annual_rate}_{inputs.original_forex}_"
        f"{inputs.current_forex}_{inputs.tenure_months}_{inputs.currency_code}"
    )


def validate_inputs(inputs: LoanInputs) -> str | None:
    """Validate loan inputs and return an error message if invalid."""
    if inputs.current_forex <= 0:
        return "Current forex rate must be positive"
    if inputs.original_forex <= 0:
        return "Original forex rate must be positive"
    if inputs.annual_rate < 0:
        return "Interest rate cannot be negative"
    if inputs.principal <= 0:
        return "Loan principal must be positive"
    if inputs.tenure_months <= 0:
        return "Loan tenure must be positive"
    if not inputs.currency_code.strip():
        return "Currency code is required"
    return None


def calculate_emi(principal: float, annual_rate: float, tenure_months: int) -> float:
    """Calculate EMI using the standard monthly compounding formula."""
    monthly_rate = annual_rate / 12 / 100
    if monthly_rate == 0:
        return principal / tenure_months
    rate_factor = (1 + monthly_rate) ** tenure_months
    return principal * monthly_rate * rate_factor / (rate_factor - 1)


def generate_amortization_schedule(
    principal: float,
    annual_rate: float,
    tenure_months: int,
    original_forex: float,
    current_forex: float,
    currency_code: str = "USD",
) -> tuple[pd.DataFrame, float, float]:
    """Generate a month-by-month amortization schedule."""
    monthly_rate = annual_rate / 12 / 100
    emi = calculate_emi(principal, annual_rate, tenure_months)

    schedule = []
    balance = principal
    total_interest = 0.0
    cumulative_savings = 0.0

    for month in range(1, tenure_months + 1):
        interest_payment = balance * monthly_rate
        principal_payment = min(emi - interest_payment, balance)
        balance = max(0.0, balance - principal_payment)

        total_interest += interest_payment

        emi_foreign_original = emi / original_forex
        emi_foreign_current = emi / current_forex
        monthly_savings = emi_foreign_original - emi_foreign_current
        cumulative_savings += monthly_savings

        schedule.append(
            {
                "Month": month,
                "EMI (INR)": round(emi, 2),
                "Principal (INR)": round(principal_payment, 2),
                "Interest (INR)": round(interest_payment, 2),
                "Balance (INR)": round(balance, 2),
                f"EMI ({currency_code} @ Original FX)": round(emi_foreign_original, 2),
                f"EMI ({currency_code} @ Current FX)": round(emi_foreign_current, 2),
                f"Monthly Savings ({currency_code})": round(monthly_savings, 2),
                f"Cumulative Savings ({currency_code})": round(cumulative_savings, 2),
            }
        )

    return pd.DataFrame(schedule), emi, total_interest


def calculate_breakeven_rate(original_forex: float, target_savings_pct: float) -> float:
    """Calculate the forex rate needed for a specific savings percentage."""
    if target_savings_pct >= 100:
        raise ValueError("Target savings must be below 100%")
    return original_forex * (100 / (100 - target_savings_pct))


def forex_sensitivity_analysis(
    principal: float,
    annual_rate: float,
    original_forex: float,
    tenure_months: int,
    currency_code: str = "USD",
) -> pd.DataFrame:
    """Generate sensitivity analysis for different forex scenarios."""
    annual_interest = principal * (annual_rate / 100)
    scenarios = []

    for pct_change in range(-15, 35, 5):
        new_forex = original_forex * (1 + pct_change / 100)
        cost_foreign_original = annual_interest / original_forex
        cost_foreign_new = annual_interest / new_forex
        savings_foreign = cost_foreign_original - cost_foreign_new
        savings_pct = (
            (savings_foreign / cost_foreign_original) * 100
            if cost_foreign_original > 0
            else 0
        )

        scenarios.append(
            {
                "FX Change (%)": pct_change,
                "Forex Rate": round(new_forex, 2),
                f"Annual Interest Cost ({currency_code})": round(cost_foreign_new, 2),
                f"Annual Savings ({currency_code})": round(savings_foreign, 2),
                "Savings (%)": round(savings_pct, 2),
            }
        )

    return pd.DataFrame(scenarios)


def calculate_results(inputs: LoanInputs) -> LoanResults:
    """Calculate all outputs from a single immutable input snapshot."""
    validation_error = validate_inputs(inputs)
    if validation_error:
        raise ValueError(validation_error)

    annual_interest_inr = inputs.principal * (inputs.annual_rate / 100)
    cost_foreign_old = annual_interest_inr / inputs.original_forex
    cost_foreign_new = annual_interest_inr / inputs.current_forex
    annual_savings_foreign = cost_foreign_old - cost_foreign_new
    savings_pct = (
        (annual_savings_foreign / cost_foreign_old) * 100
        if cost_foreign_old > 0
        else 0
    )
    effective_rate = inputs.annual_rate * (inputs.original_forex / inputs.current_forex)

    schedule_df, emi, total_interest = generate_amortization_schedule(
        inputs.principal,
        inputs.annual_rate,
        inputs.tenure_months,
        inputs.original_forex,
        inputs.current_forex,
        inputs.currency_code,
    )
    sensitivity_df = forex_sensitivity_analysis(
        inputs.principal,
        inputs.annual_rate,
        inputs.original_forex,
        inputs.tenure_months,
        inputs.currency_code,
    )
    cumulative_savings_column = f"Cumulative Savings ({inputs.currency_code})"
    total_savings_foreign = float(schedule_df[cumulative_savings_column].iloc[-1])

    return LoanResults(
        inputs=inputs,
        annual_interest_inr=annual_interest_inr,
        cost_foreign_old=cost_foreign_old,
        cost_foreign_new=cost_foreign_new,
        annual_savings_foreign=annual_savings_foreign,
        savings_pct=savings_pct,
        effective_rate=effective_rate,
        emi=emi,
        total_interest=total_interest,
        total_savings_foreign=total_savings_foreign,
        schedule_df=schedule_df,
        sensitivity_df=sensitivity_df,
    )


def export_to_excel(
    schedule_df: pd.DataFrame, summary_dict: dict, sensitivity_df: pd.DataFrame
) -> bytes:
    """Export all report data to Excel format."""
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        pd.DataFrame([summary_dict]).to_excel(writer, sheet_name="Summary", index=False)
        schedule_df.to_excel(writer, sheet_name="Amortization Schedule", index=False)
        sensitivity_df.to_excel(writer, sheet_name="Sensitivity Analysis", index=False)

    return output.getvalue()
