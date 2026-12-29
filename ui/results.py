from typing import Any, Dict

import pandas as pd
import plotly.express as px
import streamlit as st

from simulation import solve_max_spend_stable, solve_max_spend_zero
from tax_engine import calc_fed_tax, get_marginal_rate


def render_results(df: pd.DataFrame, sim_results: Dict[str, Any], params: Dict[str, Any]) -> None:
    is_single = params["is_single"]
    retire_age = params["retire_age"]
    target_lifespan = params["target_lifespan"]
    state_choice = params["state_choice"]
    state_tax_decimal = params["state_tax_decimal"]
    local_tax_decimal = params["local_tax_decimal"]

    show_trad_401k = params["show_trad_401k"]
    show_trad_ira = params["show_trad_ira"]
    show_roth_401k = params["show_roth_401k"]
    show_roth_ira = params["show_roth_ira"]
    show_brokerage = params["show_brokerage"]

    p1_salary = params["p1_salary"]
    p1_bonus = params["p1_bonus"]
    p2_salary = params["p2_salary"]
    p2_bonus = params["p2_bonus"]

    p1_trad_401k_cont = params["p1_trad_401k_cont"]
    p1_trad_401k_match = params["p1_trad_401k_match"]
    p1_trad_401k_flat = params["p1_trad_401k_flat"]
    p1_trad_ira_mo = params["p1_trad_ira_mo"]
    p1_roth_401k_cont = params["p1_roth_401k_cont"]
    p1_roth_401k_match = params["p1_roth_401k_match"]
    p1_roth_ira_mo = params["p1_roth_ira_mo"]
    p1_brok_mo = params["p1_brok_mo"]

    p2_trad_401k_cont = params["p2_trad_401k_cont"]
    p2_trad_401k_match = params["p2_trad_401k_match"]
    p2_trad_401k_flat = params["p2_trad_401k_flat"]
    p2_trad_ira_mo = params["p2_trad_ira_mo"]
    p2_roth_401k_cont = params["p2_roth_401k_cont"]
    p2_roth_401k_match = params["p2_roth_401k_match"]
    p2_roth_ira_mo = params["p2_roth_ira_mo"]
    p2_brok_mo = params["p2_brok_mo"]

    portfolio_at_retire_val = sim_results["portfolio_at_retire"]
    tot_penalties_val = sim_results["tot_penalties"]
    tot_roth_conv_net_val = sim_results["tot_roth_conv_net"]
    tot_rmd_overflow_net_val = sim_results["tot_rmd_overflow_net"]
    tot_tax_living_val = sim_results["tot_tax_living"]
    tot_tax_rmd_val = sim_results["tot_tax_rmd"]
    tot_tax_brokerage_val = sim_results["tot_tax_brokerage"]
    tot_state_tax_retired_val = sim_results["tot_state_tax_retired"]
    tot_irmaa_paid_val = sim_results["tot_irmaa_paid"]
    tot_aca_paid_val = sim_results.get("tot_aca_paid", 0.0)
    tot_aca_subsidy_val = sim_results.get("tot_aca_subsidy", 0.0)
    tot_ss_received_val = sim_results["tot_ss_received"]
    depletion_age_val = sim_results["depletion_age"]

    if "max_zero" not in st.session_state:
        st.session_state.max_zero = 0.0

    if "max_stable" not in st.session_state:
        st.session_state.max_stable = 0.0

    end_of_life_balance = df[df["Age"] == target_lifespan]["Total Ending"].iloc[0] if not df.empty else 0.0

    # ==========================================
    # RESULTS AREA (AT-A-GLANCE OVERVIEW)
    # ==========================================
    st.markdown("---")

    ret_row_data = df[df["Age"] == retire_age]
    if not ret_row_data.empty:
        r_trad = float(ret_row_data["Trad Ending"].iloc[0])
        r_roth = float(ret_row_data["Roth Ending"].iloc[0])
        r_brok = float(ret_row_data["Brok Ending"].iloc[0])
    else:
        r_trad = r_roth = r_brok = 0.0

    eol_row_data = df[df["Age"] == target_lifespan]
    if not eol_row_data.empty:
        e_trad = float(eol_row_data["Trad Ending"].iloc[0])
        e_roth = float(eol_row_data["Roth Ending"].iloc[0])
        e_brok = float(eol_row_data["Brok Ending"].iloc[0])
    else:
        e_trad = e_roth = e_brok = 0.0

    # Top KPI Strip
    kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns([1.2, 1.2, 1.1, 1.0, 1.0])
    with kpi1:
        st.metric(
            f"Portfolio at Retirement ({retire_age})",
            f"${portfolio_at_retire_val:,.0f}",
            help="Projected value of all accounts at retirement age."
        )
    with kpi2:
        st.metric(
            f"Balance at Death ({target_lifespan})",
            f"${end_of_life_balance:,.0f}",
            help=f"Projected net worth across all accounts at age {target_lifespan}."
        )
    with kpi3:
        st.metric(
            "Total Social Security",
            f"${tot_ss_received_val:,.0f}",
            help="Cumulative lifetime Social Security cash flow."
        )
    with kpi4:
        st.metric(
            "Depletion Age",
            str(depletion_age_val),
            help="Age when total portfolio reaches $0 (Never if solvent)."
        )
    with kpi5:
        st.metric(
            "Max Spend (Die at $0)",
            f"${st.session_state.max_zero:,.0f}" if st.session_state.max_zero > 0 else "—",
            help="Click 'Calculate Max Spend' below to solve."
        )

    # Main Visual Area: Stacked Area Chart + Account-Mix Pie Charts
    chart_col, pie_col = st.columns([1.85, 1.15])

    with chart_col:
        st.subheader("Account Balances Over Time")

        potential_cols = [
            "P1 Trad 401(k)",
            "P1 Trad IRA",
            "P1 Roth 401(k)",
            "P1 Roth IRA",
            "P1 Brokerage"
        ]
        if not is_single:
            potential_cols.extend([
                "P2 Trad 401(k)",
                "P2 Trad IRA",
                "P2 Roth 401(k)",
                "P2 Roth IRA",
                "P2 Brokerage"
            ])

        active_cols = [col for col in potential_cols if col in df.columns and df[col].max() > 0]

        if not df.empty and active_cols:
            ret_row = df[df["Age"] == retire_age - 1]
            if not ret_row.empty:
                active_cols.sort(key=lambda col: float(ret_row[col].iloc[0]), reverse=True)
            else:
                active_cols.sort(key=lambda col: float(df[col].max()), reverse=True)

            df_chart_long = df.melt(
                id_vars=["Age"],
                value_vars=active_cols,
                var_name="Account",
                value_name="Balance"
            )

            fig = px.area(
                df_chart_long,
                x="Age",
                y="Balance",
                color="Account",
                category_orders={"Account": active_cols}
            )
            fig.add_vline(
                x=retire_age,
                line_dash="dash",
                line_color="gray",
                annotation_text="Retire",
                annotation_position="top right"
            )
            fig.update_layout(
                yaxis_title="Balance ($)",
                xaxis_title="Age",
                legend=dict(
                    title_text="",
                    orientation="h",
                    yanchor="bottom",
                    y=-0.28,
                    xanchor="center",
                    x=0.5,
                    traceorder="reversed"
                ),
                height=440,
                margin=dict(t=20, b=0, l=0, r=0)
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No active accounts with balances to display.")

    with pie_col:
        st.subheader("Account Mix: Retirement vs. Death")
        pie_color_map = {
            "Pre-Tax (Trad)": "#636EFA",
            "Post-Tax (Roth)": "#00CC96",
            "Taxable (Brokerage)": "#EF553B"
        }

        def render_account_pie(trad_val: float, roth_val: float, brok_val: float, title: str):
            pie_df = pd.DataFrame({
                "Account Type": ["Pre-Tax (Trad)", "Post-Tax (Roth)", "Taxable (Brokerage)"],
                "Amount": [max(0.0, trad_val), max(0.0, roth_val), max(0.0, brok_val)]
            })
            pie_df = pie_df[pie_df["Amount"] > 0]
            if pie_df.empty:
                st.info(f"{title}: $0 remaining")
                return
            fig_pie = px.pie(
                pie_df,
                names="Account Type",
                values="Amount",
                color="Account Type",
                color_discrete_map=pie_color_map,
                hole=0.45,
                title=title
            )
            fig_pie.update_traces(textposition="inside", textinfo="percent")
            fig_pie.update_layout(
                height=210,
                margin=dict(t=32, b=4, l=4, r=4),
                legend=dict(font=dict(size=10))
            )
            st.plotly_chart(fig_pie, use_container_width=True)

        render_account_pie(r_trad, r_roth, r_brok, f"At Retirement (Age {retire_age})")
        render_account_pie(e_trad, e_roth, e_brok, f"At Death (Age {target_lifespan})")

    # ==========================================
    # SECONDARY DETAILS (COMPACT SUB-TABS)
    # ==========================================
    det_tab1, det_tab2, det_tab3 = st.tabs([
        "💰 Monthly Savings & Tax Arbitrage",
        "🧮 Taxes, Solvers & Strategy",
        "📋 Year-by-Year Ledger"
    ])

    with det_tab1:
        p1_trad_401k_mo = (p1_salary * p1_trad_401k_cont) / 12.0
        p1_roth_401k_mo = (p1_salary * p1_roth_401k_cont) / 12.0
        p2_trad_401k_mo = (p2_salary * p2_trad_401k_cont) / 12.0 if not is_single else 0.0
        p2_roth_401k_mo = (p2_salary * p2_roth_401k_cont) / 12.0 if not is_single else 0.0

        p1_trad_match_mo = (p1_salary * p1_trad_401k_match) / 12.0
        p1_roth_match_mo = (p1_salary * p1_roth_401k_match) / 12.0
        p2_trad_match_mo = (p2_salary * p2_trad_401k_match) / 12.0 if not is_single else 0.0
        p2_roth_match_mo = (p2_salary * p2_roth_401k_match) / 12.0 if not is_single else 0.0

        p1_flat_mo = p1_trad_401k_flat / 12.0
        p2_flat_mo = p2_trad_401k_flat / 12.0 if not is_single else 0.0

        gross_wage_total_for_tax = p1_salary + p1_bonus + (p2_salary + p2_bonus if not is_single else 0.0)
        temp_pre_tax_deductions = (p1_trad_401k_mo + p2_trad_401k_mo + p1_trad_ira_mo + p2_trad_ira_mo) * 12.0
        temp_roth_matches = (p1_roth_match_mo + p2_roth_match_mo) * 12.0
        temp_taxable_gross = max(0.0, gross_wage_total_for_tax - temp_pre_tax_deductions + temp_roth_matches)

        marginal_fed_rate = get_marginal_rate(temp_taxable_gross, is_single)
        state_relief_rate = 0.0 if state_choice == "Pennsylvania" else state_tax_decimal

        fed_tax_annual = calc_fed_tax(temp_taxable_gross, 1.0, is_single)
        if state_choice == "Pennsylvania":
            state_tax_annual = (gross_wage_total_for_tax + temp_roth_matches) * state_tax_decimal
        else:
            state_tax_annual = temp_taxable_gross * state_tax_decimal
        local_tax_annual = (gross_wage_total_for_tax + temp_roth_matches) * local_tax_decimal
        total_tax_burden_mo = (fed_tax_annual + state_tax_annual + local_tax_annual) / 12.0

        total_employee = (
            p1_trad_401k_mo + p1_roth_401k_mo + p1_trad_ira_mo + p1_roth_ira_mo + p1_brok_mo +
            p2_trad_401k_mo + p2_roth_401k_mo + p2_trad_ira_mo + p2_roth_ira_mo + p2_brok_mo
        )
        total_employer_match = (
            p1_trad_match_mo + p1_roth_match_mo +
            p2_trad_match_mo + p2_roth_match_mo
        )
        total_employer_flat = p1_flat_mo + p2_flat_mo
        total_employer = total_employer_match + total_employer_flat
        total_saved = total_employee + total_employer

        def calc_diff(amount_mo: float, is_deduction: bool) -> float:
            if amount_mo == 0:
                return 0.0
            if is_deduction:
                return -amount_mo * (marginal_fed_rate + state_relief_rate)
            return amount_mo * (marginal_fed_rate + state_tax_decimal + local_tax_decimal)

        p1_trad_401k_diff = calc_diff(p1_trad_401k_mo, True)
        p1_trad_ira_diff = calc_diff(p1_trad_ira_mo, True)
        p1_roth_match_diff = calc_diff(p1_roth_match_mo, False)
        p2_trad_401k_diff = calc_diff(p2_trad_401k_mo, True)
        p2_trad_ira_diff = calc_diff(p2_trad_ira_mo, True)
        p2_roth_match_diff = calc_diff(p2_roth_match_mo, False)

        total_tax_differential_mo = (
            p1_trad_401k_diff + p1_trad_ira_diff + p1_roth_match_diff +
            p2_trad_401k_diff + p2_trad_ira_diff + p2_roth_match_diff
        )

        def fmt_row(label: str, val: float, match_val: float = 0.0, tax_diff: float = 0.0, flat_val: float = 0.0) -> str:
            if abs(tax_diff) >= 1.0:
                sign = "+" if tax_diff > 0 else "-"
                diff_str = f" | *Tax: {sign}\\${abs(tax_diff):,.0f}*"
            else:
                diff_str = " | *Tax: \\$0*"
            emp_parts = []
            if match_val > 0:
                emp_parts.append(f"\\${match_val:,.0f} Match")
            if flat_val > 0:
                emp_parts.append(f"\\${flat_val:,.0f} Flat (\\${flat_val * 12:,.0f}/yr)")
            emp_str = f" *(+ {' + '.join(emp_parts)})*" if emp_parts else ""
            return f"- {label}: \\${val:,.0f}{emp_str}{diff_str}"

        employer_breakdown = (
            f" *(\\${total_employer_match:,.0f} Match + \\${total_employer_flat:,.0f} Flat)*"
            if total_employer_flat > 0 else ""
        )

        if is_single:
            cont_col1, cont_col3 = st.columns(2)
            with cont_col1:
                st.markdown("**Person 1 Monthly Savings**")
                if show_trad_401k:
                    st.markdown(fmt_row("Trad 401(k)", p1_trad_401k_mo, p1_trad_match_mo, p1_trad_401k_diff, p1_flat_mo))
                if show_trad_ira:
                    st.markdown(fmt_row("Trad IRA", p1_trad_ira_mo, 0.0, p1_trad_ira_diff))
                if show_roth_401k:
                    st.markdown(fmt_row("Roth 401(k)", p1_roth_401k_mo, p1_roth_match_mo, p1_roth_match_diff))
                if show_roth_ira:
                    st.markdown(fmt_row("Roth IRA", p1_roth_ira_mo))
                if show_brokerage:
                    st.markdown(fmt_row("Brokerage", p1_brok_mo))
            with cont_col3:
                st.markdown("**Total Household Monthly**")
                st.metric(
                    "Total Monthly Saved",
                    f"${total_saved:,.0f}",
                    help="Combined monthly employee contributions, employer matches, and flat employer contributions across all active accounts."
                )
                diff_sign = "+" if total_tax_differential_mo > 0 else "-"
                st.markdown(f"- **Employee:** \\${total_employee:,.0f} | **Employer:** \\${total_employer:,.0f}{employer_breakdown}")
                st.markdown(f"- **Tax Differential:** {diff_sign}\\${abs(total_tax_differential_mo):,.0f}/mo | **Tax Burden:** \\${total_tax_burden_mo:,.0f}/mo")
        else:
            cont_col1, cont_col2, cont_col3 = st.columns(3)
            with cont_col1:
                st.markdown("**Person 1 Monthly Savings**")
                if show_trad_401k:
                    st.markdown(fmt_row("Trad 401(k)", p1_trad_401k_mo, p1_trad_match_mo, p1_trad_401k_diff, p1_flat_mo))
                if show_trad_ira:
                    st.markdown(fmt_row("Trad IRA", p1_trad_ira_mo, 0.0, p1_trad_ira_diff))
                if show_roth_401k:
                    st.markdown(fmt_row("Roth 401(k)", p1_roth_401k_mo, p1_roth_match_mo, p1_roth_match_diff))
                if show_roth_ira:
                    st.markdown(fmt_row("Roth IRA", p1_roth_ira_mo))
                if show_brokerage:
                    st.markdown(fmt_row("Brokerage", p1_brok_mo))
            with cont_col2:
                st.markdown("**Person 2 Monthly Savings**")
                if show_trad_401k:
                    st.markdown(fmt_row("Trad 401(k)", p2_trad_401k_mo, p2_trad_match_mo, p2_trad_401k_diff, p2_flat_mo))
                if show_trad_ira:
                    st.markdown(fmt_row("Trad IRA", p2_trad_ira_mo, 0.0, p2_trad_ira_diff))
                if show_roth_401k:
                    st.markdown(fmt_row("Roth 401(k)", p2_roth_401k_mo, p2_roth_match_mo, p2_roth_match_diff))
                if show_roth_ira:
                    st.markdown(fmt_row("Roth IRA", p2_roth_ira_mo))
                if show_brokerage:
                    st.markdown(fmt_row("Brokerage", p2_brok_mo))
            with cont_col3:
                st.markdown("**Total Household Monthly**")
                st.metric(
                    "Total Monthly Saved",
                    f"${total_saved:,.0f}",
                    help="Combined monthly employee contributions, employer matches, and flat employer contributions across all active accounts."
                )
                diff_sign = "+" if total_tax_differential_mo > 0 else "-"
                st.markdown(f"- **Employee:** \\${total_employee:,.0f} | **Employer:** \\${total_employer:,.0f}{employer_breakdown}")
                st.markdown(f"- **Tax Differential:** {diff_sign}\\${abs(total_tax_differential_mo):,.0f}/mo | **Tax Burden:** \\${total_tax_burden_mo:,.0f}/mo")

        st.markdown("---")
        base_fed_tax_now = calc_fed_tax(gross_wage_total_for_tax + temp_roth_matches, 1.0, is_single)
        tax_savings_yr = base_fed_tax_now - fed_tax_annual
        current_marginal_rate = marginal_fed_rate * 100.0
        if not df.empty:
            df_ret = df[df["Age"] >= retire_age]
            total_ret_fed_tax = df_ret["Fed Ordinary Tax"].sum()
            total_ret_gross_withdrawals = df_ret["Trad Withdrawals"].sum()
            ret_effective_rate = (
                total_ret_fed_tax / total_ret_gross_withdrawals * 100.0
            ) if total_ret_gross_withdrawals > 0 else 0.0
        else:
            ret_effective_rate = 0.0

        arb_col1, arb_col2, arb_col3 = st.columns(3)
        arb_col1.metric(
            "Current Federal Marginal Bracket",
            f"{current_marginal_rate:.1f}%",
            help="Highest federal ordinary income tax bracket reached on current household taxable wages after pre-tax deductions."
        )
        arb_col2.metric(
            "Upfront Federal Tax Savings",
            f"${tax_savings_yr:,.0f} / yr",
            help="Estimated annual federal income tax saved today from pre-tax 401(k) and Traditional IRA deductions."
        )
        arb_col3.metric(
            "Effective Retirement Tax Rate",
            f"{ret_effective_rate:.1f}%",
            help="Total federal ordinary income tax paid in retirement divided by total Traditional account withdrawals."
        )

        if current_marginal_rate > (ret_effective_rate + 2.0):
            st.success(f"**Tax Arbitrage Check:** Avoiding **{current_marginal_rate:.1f}%** now vs. **{ret_effective_rate:.1f}%** in retirement — Traditional contributions are highly efficient.")
        elif current_marginal_rate < ret_effective_rate:
            st.error(f"**Tax Torpedo Warning:** Avoiding **{current_marginal_rate:.1f}%** now vs. **{ret_effective_rate:.1f}%** in retirement — Roth contributions may be attractive.")
        else:
            st.info("**Tax Arbitrage Check:** Current marginal rate and retirement effective rate are close.")

    with det_tab2:
        solve_c1, solve_c2, solve_c3 = st.columns([1.2, 1.4, 1.4])
        with solve_c1:
            if st.button("Calculate Maximum Spend Limits", type="primary"):
                with st.spinner("Running optimization solvers..."):
                    st.session_state.max_zero = solve_max_spend_zero(params)
                    st.session_state.max_stable = solve_max_spend_stable(params, portfolio_at_retire_val)
                st.rerun()

        with solve_c2:
            st.metric(
                "Max Spend (Die at $0)",
                f"${st.session_state.max_zero:,.0f}",
                help="Maximum gross annual retirement income target that depletes the portfolio to $0 at your target lifespan."
            )
        with solve_c3:
            st.metric(
                "Stable Spend (Preserve Principal)",
                f"${st.session_state.max_stable:,.0f}",
                help="Maximum gross annual retirement income target that ends at your target lifespan with the same balance you had at retirement."
            )

        st.markdown("---")
        tax_col1, tax_col2, tax_col3, tax_col4 = st.columns(4)
        with tax_col1:
            st.metric(
                "Federal Tax (Living)",
                f"${tot_tax_living_val:,.0f}",
                help="Cumulative federal ordinary income tax paid in retirement to fund living expenses (excluding Roth conversion and RMD overflow taxes)."
            )
            st.metric(
                "Federal Cap Gains",
                f"${tot_tax_brokerage_val:,.0f}",
                help="Cumulative federal long-term capital gains tax paid on taxable brokerage withdrawals in retirement."
            )
        with tax_col2:
            st.metric(
                "State Tax (Retirement)",
                f"${tot_state_tax_retired_val:,.0f}",
                help="Cumulative state income and capital gains taxes paid during retirement."
            )
            st.metric(
                "Early Penalties Paid",
                f"${tot_penalties_val:,.0f}",
                help="Cumulative IRS early withdrawal penalties assessed on pre-tax or non-qualifying Roth withdrawals taken before the penalty-free age."
            )
            st.metric(
                "ACA Premiums Paid (Pre-65)",
                f"${tot_aca_paid_val:,.0f}",
                help="Cumulative net out-of-pocket ACA marketplace premiums paid during retired years under age 65 when ACA modeling is enabled."
            )
        with tax_col3:
            st.metric(
                "Roth Conversions",
                f"${tot_roth_conv_net_val:,.0f}",
                help="Cumulative Traditional balances converted into Roth IRAs (both before and after penalty age) prior to RMD start age."
            )
            st.metric(
                "Medicare IRMAA Surcharges",
                f"${tot_irmaa_paid_val:,.0f}",
                help="Cumulative Medicare Part B and Part D income-related surcharges paid at age 65+ when IRMAA modeling is enabled."
            )
            st.metric(
                "ACA Subsidies Captured",
                f"${tot_aca_subsidy_val:,.0f}",
                help="Cumulative ACA marketplace Premium Tax Credits captured during retired years under age 65 when ACA modeling is enabled."
            )
        with tax_col4:
            st.metric(
                "RMD Overflows to Brokerage",
                f"${tot_rmd_overflow_net_val:,.0f}",
                help="Cumulative net after-tax Required Minimum Distribution amounts exceeding spending needs that are swept into Taxable Brokerage."
            )
            st.metric(
                "Taxes: RMD Overflows",
                f"${tot_tax_rmd_val:,.0f}",
                help="Estimated cumulative federal ordinary income tax attributable to RMD amounts exceeding your living expenses."
            )

    with det_tab3:
        st.dataframe(df, use_container_width=True)
