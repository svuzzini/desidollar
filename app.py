from datetime import datetime

import pandas as pd
import streamlit as st

from calculations import (
    LoanInputs,
    calculate_breakeven_rate,
    calculate_results,
    export_to_excel,
    get_calculation_hash,
    validate_inputs,
)


CURRENCY_PRESETS = {
    "USD": {"label": "USD-INR", "original": 83.0, "current": 90.5},
    "GBP": {"label": "GBP-INR", "original": 105.0, "current": 115.0},
    "EUR": {"label": "EUR-INR", "original": 90.0, "current": 98.0},
    "AED": {"label": "AED-INR", "original": 22.5, "current": 24.6},
    "SGD": {"label": "SGD-INR", "original": 61.5, "current": 67.0},
}


def apply_currency_preset(currency_code: str) -> None:
    preset = CURRENCY_PRESETS[currency_code]
    st.session_state.currency_code = currency_code
    st.session_state.original_forex = preset["original"]
    st.session_state.current_forex = preset["current"]


def format_money(amount: float, currency_code: str) -> str:
    return f"{amount:,.2f} {currency_code}"


# --- Page Configuration ---
st.set_page_config(
    page_title="DesiDollar - Smart Loan Calculator",
    page_icon="💰",
    layout="wide",
)

# --- Custom CSS for better styling ---
st.markdown(
    """
<style>
    .stTabs [data-baseweb="tab-list"] {
        gap: 24px;
    }
    .stTabs [data-baseweb="tab"] {
        padding: 10px 24px;
    }
</style>
""",
    unsafe_allow_html=True,
)

# --- Title and Introduction ---
st.title("💰 DesiDollar")
st.markdown(
    """
**Making Your Dollars Work Harder** — The smart loan calculator for global Indians.
Understand your effective savings on home loans when earning in USD, GBP, or other currencies.
"""
)

# --- Initialize Session State ---
st.session_state.setdefault("loan_history", [])
st.session_state.setdefault("last_calc_hash", None)
st.session_state.setdefault("currency_code", "USD")
st.session_state.setdefault("original_forex", CURRENCY_PRESETS["USD"]["original"])
st.session_state.setdefault("current_forex", CURRENCY_PRESETS["USD"]["current"])

# --- Sidebar: User Inputs ---
with st.sidebar:
    st.header("📊 Loan Configuration")

    st.subheader("Loan Details")

    loan_principal_inr = st.number_input(
        "Loan Principal (INR)",
        min_value=100000.0,
        value=15000000.0,
        step=100000.0,
        format="%.2f",
        help="The total loan amount in Indian Rupees",
    )

    interest_rate = st.number_input(
        "Annual Interest Rate (%)",
        min_value=0.0,
        max_value=30.0,
        value=7.9,
        step=0.1,
        help="The annual interest rate on the loan",
    )

    loan_tenure_months = st.number_input(
        "Loan Tenure (Months)",
        min_value=12,
        max_value=360,
        value=240,
        step=12,
        help="Total loan duration in months",
    )

    st.subheader("Forex Rates")

    currency_code = st.selectbox(
        "Earning Currency",
        list(CURRENCY_PRESETS.keys()),
        key="currency_code",
        help="Currency you earn in and use to measure INR loan costs",
    )

    st.markdown("**Quick Presets:**")
    preset_cols = st.columns(2)
    for index, preset_currency in enumerate(CURRENCY_PRESETS):
        with preset_cols[index % 2]:
            st.button(
                preset_currency,
                help=CURRENCY_PRESETS[preset_currency]["label"],
                on_click=apply_currency_preset,
                args=(preset_currency,),
                width="stretch",
            )

    original_forex = st.number_input(
        f"Original Forex Rate ({currency_code}/INR)",
        min_value=1.0,
        max_value=300.0,
        step=0.1,
        key="original_forex",
        help="The INR exchange rate for one unit of your earning currency when you took the loan",
    )

    current_forex = st.number_input(
        f"Current Forex Rate ({currency_code}/INR)",
        min_value=1.0,
        max_value=300.0,
        step=0.1,
        key="current_forex",
        help="The current INR exchange rate for one unit of your earning currency",
    )

    st.divider()
    calculate_button = st.button(
        "🧮 Calculate Savings", type="primary", width="stretch"
    )

current_inputs = LoanInputs(
    principal=loan_principal_inr,
    annual_rate=interest_rate,
    tenure_months=int(loan_tenure_months),
    original_forex=original_forex,
    current_forex=current_forex,
    currency_code=currency_code,
)
current_hash = get_calculation_hash(current_inputs)

# --- Main Content Area ---
if calculate_button:
    validation_error = validate_inputs(current_inputs)
    if validation_error:
        st.error(validation_error)
        st.stop()

    try:
        results = calculate_results(current_inputs)
    except ValueError as error:
        st.error(str(error))
        st.stop()

    st.session_state["results"] = results
    st.session_state.last_calc_hash = current_hash

    if not st.session_state.loan_history or st.session_state.loan_history[-1]["hash"] != current_hash:
        st.session_state.loan_history.append(
            {
                "hash": current_hash,
                "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M"),
                "currency": current_inputs.currency_code,
                "principal": current_inputs.principal,
                "rate": current_inputs.annual_rate,
                "original_fx": current_inputs.original_forex,
                "current_fx": current_inputs.current_forex,
                "annual_savings": results.annual_savings_foreign,
                "savings_pct": results.savings_pct,
            }
        )

# Display results if available
if "results" in st.session_state:
    results = st.session_state["results"]
    inputs = results.inputs
    currency = inputs.currency_code
    monthly_savings_col = f"Monthly Savings ({currency})"
    cumulative_savings_col = f"Cumulative Savings ({currency})"
    annual_savings_col = f"Annual Savings ({currency})"
    annual_cost_col = f"Annual Interest Cost ({currency})"

    if st.session_state.last_calc_hash != current_hash:
        st.info(
            "Sidebar inputs have changed since this report was calculated. "
            "Click Calculate Savings to refresh the analysis."
        )

    tab1, tab2, tab3, tab4, tab5 = st.tabs(
        [
            "📈 Overview",
            "📊 Amortization",
            "🎯 Sensitivity Analysis",
            "📜 History",
            "💾 Export",
        ]
    )

    with tab1:
        st.header("Savings Overview")

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            st.metric(
                label=f"Annual Savings ({currency})",
                value=format_money(results.annual_savings_foreign, currency),
                delta=f"{results.savings_pct:.2f}%",
            )

        with col2:
            st.metric(
                label="Effective Interest Rate",
                value=f"{results.effective_rate:.2f}%",
                delta=f"{results.effective_rate - inputs.annual_rate:.2f}%",
            )

        with col3:
            st.metric(
                label="Monthly EMI",
                value=f"₹{results.emi:,.0f}",
                delta=format_money(results.emi / inputs.current_forex, currency),
            )

        with col4:
            st.metric(
                label=f"Total EMI Savings ({currency})",
                value=format_money(results.total_savings_foreign, currency),
                delta=f"Over {inputs.tenure_months} months",
                delta_color="off",
            )

        st.divider()

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("💵 Annual Interest Cost Comparison")
            comparison_data = {
                "Scenario": ["At Original FX", "At Current FX", "Annual Savings"],
                f"Annual Interest ({currency})": [
                    format_money(results.cost_foreign_old, currency),
                    format_money(results.cost_foreign_new, currency),
                    format_money(results.annual_savings_foreign, currency),
                ],
            }
            st.dataframe(
                pd.DataFrame(comparison_data),
                hide_index=True,
                width="stretch",
            )

            chart_data = pd.DataFrame(
                {
                    "Forex Rate": ["Original Rate", "Current Rate"],
                    f"Annual Cost ({currency})": [
                        results.cost_foreign_old,
                        results.cost_foreign_new,
                    ],
                }
            )
            st.bar_chart(chart_data.set_index("Forex Rate"), color="#FF4B4B")

        with col2:
            st.subheader("📊 Loan Summary")
            summary_data = {
                "Metric": [
                    "Loan Principal",
                    "Nominal Interest Rate",
                    "Effective Interest Rate",
                    "Monthly EMI (INR)",
                    "Total Interest Payable",
                    "Forex Appreciation",
                ],
                "Value": [
                    f"₹{inputs.principal:,.0f}",
                    f"{inputs.annual_rate}%",
                    f"{results.effective_rate:.2f}%",
                    f"₹{results.emi:,.0f}",
                    f"₹{results.total_interest:,.0f}",
                    f"{((inputs.current_forex / inputs.original_forex) - 1) * 100:.2f}%",
                ],
            }
            st.dataframe(
                pd.DataFrame(summary_data),
                hide_index=True,
                width="stretch",
            )

            if results.annual_savings_foreign > 0:
                st.success(
                    f"""
                    **💡 Key Insight:** Your effective interest rate has dropped from
                    {inputs.annual_rate}% to {results.effective_rate:.2f}% due to
                    {currency} appreciation. Total EMI savings over the loan tenure are
                    approximately **{format_money(results.total_savings_foreign, currency)}**.
                    """
                )
            else:
                st.warning(
                    f"""
                    **⚠️ Alert:** {currency} has weakened, increasing your effective cost.
                    Your annual interest cost is higher by
                    **{format_money(abs(results.annual_savings_foreign), currency)}**.
                    """
                )

    with tab2:
        st.header("📊 Amortization Schedule")

        schedule_df = results.schedule_df

        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Payments", f"₹{results.emi * inputs.tenure_months:,.0f}")
        with col2:
            st.metric("Total Interest", f"₹{results.total_interest:,.0f}")
        with col3:
            st.metric(
                f"Cumulative Savings ({currency})",
                format_money(schedule_df[cumulative_savings_col].iloc[-1], currency),
            )

        st.divider()

        view_option = st.radio(
            "View Options",
            ["Full Schedule", "Yearly Summary", "First/Last 12 Months"],
            horizontal=True,
        )

        if view_option == "Full Schedule":
            st.dataframe(schedule_df, hide_index=True, width="stretch", height=400)
        elif view_option == "Yearly Summary":
            yearly_source = schedule_df.copy()
            yearly_source["Year"] = ((yearly_source["Month"] - 1) // 12) + 1
            yearly_summary = (
                yearly_source.groupby("Year")
                .agg(
                    {
                        "Principal (INR)": "sum",
                        "Interest (INR)": "sum",
                        monthly_savings_col: "sum",
                    }
                )
                .reset_index()
            )
            yearly_summary.columns = [
                "Year",
                "Principal Paid (INR)",
                "Interest Paid (INR)",
                f"Total Savings ({currency})",
            ]
            st.dataframe(yearly_summary, hide_index=True, width="stretch")
        else:
            st.subheader("First 12 Months")
            st.dataframe(schedule_df.head(12), hide_index=True, width="stretch")

            st.subheader("Last 12 Months")
            st.dataframe(schedule_df.tail(12), hide_index=True, width="stretch")

        st.subheader("Loan Balance Progression")
        balance_chart = schedule_df[["Month", "Balance (INR)"]].set_index("Month")
        st.line_chart(balance_chart)

        st.subheader("Cumulative Savings Over Time")
        savings_chart = schedule_df[["Month", cumulative_savings_col]].set_index("Month")
        st.area_chart(savings_chart, color="#10B981")

    with tab3:
        st.header("🎯 Forex Sensitivity Analysis")
        st.markdown(
            """
            This analysis shows how your savings change with different forex rate movements.
            Positive FX change means your earning currency strengthened against INR.
            """
        )

        sensitivity_df = results.sensitivity_df

        current_fx_change = ((inputs.current_forex / inputs.original_forex) - 1) * 100
        st.info(
            f"**Current Scenario:** Forex has changed by {current_fx_change:.1f}% "
            f"from {inputs.original_forex} to {inputs.current_forex}"
        )

        st.dataframe(
            sensitivity_df.style.background_gradient(subset=[annual_savings_col], cmap="RdYlGn"),
            hide_index=True,
            width="stretch",
        )

        st.subheader("Breakeven Analysis")
        col1, col2 = st.columns(2)

        with col1:
            target_savings = st.slider("Target Savings (%)", -20, 50, 10, 5)
            breakeven_rate = calculate_breakeven_rate(
                inputs.original_forex, target_savings
            )
            st.metric(
                "Required Forex Rate",
                f"₹{breakeven_rate:.2f}/{currency}",
                delta=f"{((breakeven_rate / inputs.original_forex) - 1) * 100:.1f}% from original",
            )

        with col2:
            st.markdown(
                """
                **Understanding Breakeven:**
                - If forex reaches the calculated value, you achieve your target savings
                - Higher target savings require stronger earning currency
                - Use this to plan your prepayment strategy
                """
            )

        st.subheader("Savings vs Forex Movement")
        chart_df = sensitivity_df[["FX Change (%)", annual_savings_col]].set_index(
            "FX Change (%)"
        )
        st.bar_chart(chart_df)

    with tab4:
        st.header("📜 Calculation History")

        if st.session_state.loan_history:
            history_df = pd.DataFrame(st.session_state.loan_history).drop(columns=["hash"])
            st.dataframe(history_df, hide_index=True, width="stretch")

            if st.button("Clear History"):
                st.session_state.loan_history = []
                st.rerun()
        else:
            st.info("No calculation history yet. Run some calculations to see them here.")

    with tab5:
        st.header("💾 Export Data")

        col1, col2 = st.columns(2)

        with col1:
            st.subheader("Export to CSV")

            csv_schedule = results.schedule_df.to_csv(index=False)
            st.download_button(
                label="📥 Download Amortization Schedule",
                data=csv_schedule,
                file_name=f"amortization_schedule_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
            )

            csv_sensitivity = results.sensitivity_df.to_csv(index=False)
            st.download_button(
                label="📥 Download Sensitivity Analysis",
                data=csv_sensitivity,
                file_name=f"sensitivity_analysis_{datetime.now().strftime('%Y%m%d')}.csv",
                mime="text/csv",
            )

        with col2:
            st.subheader("Export to Excel")

            summary_dict = {
                "Currency": currency,
                "Loan Principal (INR)": inputs.principal,
                "Interest Rate (%)": inputs.annual_rate,
                "Loan Tenure (Months)": inputs.tenure_months,
                "Original Forex Rate": inputs.original_forex,
                "Current Forex Rate": inputs.current_forex,
                "Monthly EMI (INR)": results.emi,
                "Total Interest (INR)": results.total_interest,
                f"Annual Savings ({currency})": results.annual_savings_foreign,
                "Savings Percentage": results.savings_pct,
                "Effective Rate (%)": results.effective_rate,
                f"Total EMI Savings ({currency})": results.total_savings_foreign,
            }

            try:
                excel_data = export_to_excel(
                    results.schedule_df, summary_dict, results.sensitivity_df
                )
                st.download_button(
                    label="📥 Download Complete Report (Excel)",
                    data=excel_data,
                    file_name=f"forex_loan_analysis_{datetime.now().strftime('%Y%m%d')}.xlsx",
                    mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                )
            except ImportError:
                st.warning("Excel export requires 'openpyxl'. Install it with: pip install openpyxl")
            except Exception as error:
                st.error(f"Excel export failed: {error}")

else:
    st.info(
        "👈 Enter your loan details in the sidebar and click 'Calculate Savings' "
        "to see your forex advantage analysis."
    )

    with st.expander("💡 How to use this calculator"):
        st.markdown(
            """
            1. **Enter Loan Details**: Input your loan principal, interest rate, and tenure
            2. **Set Forex Rates**: Choose your earning currency and enter forex rates
            3. **Calculate**: Click the calculate button to see your savings analysis
            4. **Explore**: Use the tabs to view overview, amortization, sensitivity, history, and exports
            """
        )

    with st.expander("📊 Example Scenario"):
        st.markdown(
            """
            **Scenario**: ₹1.5 Crore loan at 7.9% interest for 20 years
            - Original forex rate: ₹83/USD
            - Current forex rate: ₹90.5/USD

            **Result**: USD has appreciated by about 9%, reducing the effective interest rate
            from 7.9% to about 7.25%.
            """
        )

st.divider()
st.markdown(
    """
<div style="text-align: center; color: #666; font-size: 0.8em;">
    <p>💡 <strong>Disclaimer:</strong> This calculator is for educational purposes only.
    Actual savings may vary based on exact forex rates and loan terms.
    Consult a financial advisor for investment decisions.</p>
    <p>💰 <strong>DesiDollar</strong> — Making Your Dollars Work Harder | v2.1</p>
</div>
""",
    unsafe_allow_html=True,
)
