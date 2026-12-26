from typing import Any, Dict

import pandas as pd
import plotly.express as px
import streamlit as st

from simulation import run_monte_carlo


def render_monte_carlo_tab(params: Dict[str, Any]) -> None:
    target_gross_income = params["target_gross_income"]
    current_age = params["current_age"]
    target_lifespan = params["target_lifespan"]

    st.title(" Monte Carlo Stress Test")

    st.markdown("""
        Deterministic projections assume you earn exactly your target return every single year. The real world is far more chaotic. 
        This engine runs your current financial profile through a stochastic simulator, introducing randomized volatility to test the mathematical durability of your retirement plan against **Sequence of Returns Risk** (e.g., suffering a major bear market right when you retire).
        """)

    mc_c1, mc_c2, mc_c3 = st.columns(3)

    with mc_c1:
        n_simulations = st.slider(
            "Number of Simulations",
            min_value=100,
            max_value=1000,
            value=250,
            step=50,
            help="Higher numbers create smoother probability bands but take longer to process."
        )

    with mc_c2:
        vol_pre = st.number_input(
            "Pre-Retirement Volatility (Standard Deviation %)",
            value=15.0,
            step=1.0,
            help="Expected volatility during accumulation (15% is standard for an S&P 500 equivalent portfolio)."
        ) / 100.0

    with mc_c3:
        vol_post = st.number_input(
            "Post-Retirement Volatility (Standard Deviation %)",
            value=8.0,
            step=1.0,
            help="Expected volatility during decumulation (8% is standard for a conservative 60/40 blended portfolio)."
        ) / 100.0

    if st.button(" Run Monte Carlo Simulation", type="primary"):
        with st.spinner(f"Simulating {n_simulations} alternative timelines. Please wait..."):
            all_balances, successes = run_monte_carlo(
                params,
                target_gross_income,
                n_simulations,
                vol_pre,
                vol_post
            )

            if all_balances:
                df_mc = pd.DataFrame(all_balances).T
                df_mc.index = list(range(current_age, target_lifespan + 1))

                p10 = df_mc.quantile(0.10, axis=1)
                p50 = df_mc.quantile(0.50, axis=1)
                p90 = df_mc.quantile(0.90, axis=1)

                df_plot = pd.DataFrame({
                    "10th Percentile (Pessimistic)": p10,
                    "50th Percentile (Median)": p50,
                    "90th Percentile (Optimistic)": p90
                })

                success_rate = (successes / n_simulations) * 100.0

                st.markdown("---")

                kpi_mc1, kpi_mc2 = st.columns(2)

                with kpi_mc1:
                    if success_rate >= 85.0:
                        st.success(f"**Probability of Success:** {success_rate:.1f}%")
                    elif success_rate >= 70.0:
                        st.warning(f"**Probability of Success:** {success_rate:.1f}%")
                    else:
                        st.error(f"**Probability of Success:** {success_rate:.1f}%")

                with kpi_mc2:
                    st.info(f"**Median Terminal Balance:** \\${p50.iloc[-1]:,.0f}")

                fig_mc = px.line(
                    df_plot,
                    title="Stochastic Portfolio Projections (Confidence Intervals)",
                    labels={
                        "index": "Age",
                        "value": "Total Portfolio Balance ($)",
                        "variable": "Scenario Outcome"
                    }
                )

                st.plotly_chart(fig_mc, use_container_width=True)
