import streamlit as st


def render_manual_tab() -> None:
    st.header(" User Manual & Explainer")

    st.markdown("""
        ### How to use this dashboard
        This tool mathematically simulates your accumulation and decumulation strategy through end-of-life to optimize asset location and prevent unnecessary taxation.

        #### 1. Setup Your Base Case
        Begin by defining your basic global rules, including household size, inflation assumptions, and the account buckets you actively use. Then, establish your salaries and standard account balances.

        #### 2. The Three Phases of Decumulation
        The engine automatically models three distinct regulatory phases of retirement:
        * **Phase 1 (Penalty Years):** Before age 59½ (or 55 if utilizing the Rule of 55), the engine actively protects your pre-tax assets by prioritizing Roth and Brokerage drawdowns to avoid the IRS 10% early withdrawal excise tax.
        * **Phase 2 (Levelized Drawdown):** Once the penalty drops off, the engine calculates a levelized amortization of your pre-tax (Traditional) balance over your remaining life expectancy. This guarantees you drain the pre-tax bucket steadily, avoiding future tax bracket creep. Any excess funds withdrawn are automatically swept into your Roth account as a **Roth Conversion**.
        * **Phase 3 (RMDs):** At age 75, the IRS mandates Required Minimum Distributions based on their life-expectancy tables. If these forced distributions exceed your lifestyle needs, the engine sweeps the excess directly into your Taxable Brokerage, where it builds a new cost basis.

        #### 3. Analyzing the Cash Flow Rollforward
        The table at the bottom of the main dashboard tracks the exact flow of every dollar in any given year. For each account bucket, it displays the math identically:
        `Beginning Balance` + `Additions` - `Withdrawals` + `Investment Growth` = `Ending Balance`
        """)


def render_financial_story_tab() -> None:
    st.header(" The Financial Story")

    st.info(
        " This module is currently under construction and will be reworked in a future update. Check back soon!"
    )

    # [COMMENTED OUT LEGACY CODE FOR FUTURE REWORK]
    # if not df.empty:
    #    ...
