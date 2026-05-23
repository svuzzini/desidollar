import pytest

from calculations import (
    LoanInputs,
    calculate_breakeven_rate,
    calculate_emi,
    calculate_results,
    forex_sensitivity_analysis,
    generate_amortization_schedule,
)


def test_calculate_emi_handles_zero_interest_rate():
    assert calculate_emi(120_000, 0, 12) == 10_000


def test_calculate_emi_matches_standard_formula():
    emi = calculate_emi(15_000_000, 7.9, 240)

    assert emi == pytest.approx(124_534.09, abs=0.01)


def test_amortization_schedule_reaches_zero_balance_and_sums_interest():
    schedule_df, emi, total_interest = generate_amortization_schedule(
        1_000_000, 8.0, 120, 80.0, 88.0
    )

    assert len(schedule_df) == 120
    assert schedule_df["Balance (INR)"].iloc[-1] == pytest.approx(0, abs=0.01)
    assert schedule_df["Interest (INR)"].sum() == pytest.approx(total_interest, abs=1.0)
    assert emi > 0


def test_calculate_results_keeps_inputs_snapshot_and_consistent_savings():
    inputs = LoanInputs(
        principal=15_000_000,
        annual_rate=7.9,
        tenure_months=240,
        original_forex=83.0,
        current_forex=90.5,
        currency_code="USD",
    )

    results = calculate_results(inputs)
    final_cumulative = results.schedule_df["Cumulative Savings (USD)"].iloc[-1]

    assert results.inputs == inputs
    assert results.total_savings_foreign == pytest.approx(final_cumulative, abs=0.01)
    assert results.effective_rate == pytest.approx(7.2453, abs=0.0001)


def test_sensitivity_analysis_uses_requested_currency_label():
    sensitivity_df = forex_sensitivity_analysis(1_000_000, 8.0, 80.0, 120, "GBP")

    assert "Annual Interest Cost (GBP)" in sensitivity_df.columns
    assert "Annual Savings (GBP)" in sensitivity_df.columns


def test_breakeven_rate_calculates_required_forex_for_target_savings():
    assert calculate_breakeven_rate(80.0, 20) == pytest.approx(100.0)
