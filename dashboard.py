import os
import sys

import streamlit as st

from config import (  # noqa: F401
    GLIDE_OPTIONS,
    RET_EXEMPT_STATES,
    US_STATES,
    ZERO_TAX_STATES,
    get_default_config,
)
from simulation import build_results_dataframe, run_simulation
from tax_engine import (  # noqa: F401
    calc_aca_fpl,
    calc_aca_subsidy_and_net,
    calc_fed_cg_tax,
    calc_fed_tax,
    calc_irmaa_surcharge,
    calc_ss_multiplier,
    calc_taxable_ss,
    estimate_pia,
    get_aca_cliffs,
    get_glide_return_custom,
    get_gross_for_net_total,
    get_irmaa_cliffs,
    get_marginal_rate,
    get_rmd_divisor,
    get_smile_spending,
    withdraw_from_dual_brokerage_dynamic,
    withdraw_proportional,
)
from ui.inputs import init_inputs, render_input_tabs, render_profile_download, unpack_params
from ui.manual import render_manual_tab
from ui.monte_carlo import render_monte_carlo_tab
from ui.results import render_results
from ui.sidebar import render_sidebar

# Hide sidebar by default
st.set_page_config(page_title="Retirement Dashboard", layout="wide", initial_sidebar_state="collapsed")

config = get_default_config()

# ==========================================
# UI RENDERING & SIMULATION EXECUTION
# ==========================================
# (Skipped entirely when pytest loads the file)
if not getattr(sys, "testing", False):
    base_dir = os.path.dirname(os.path.abspath(__file__))
    profile_container, config, sidebar_params = render_sidebar(base_dir)

    st.title("Auto-Optimized Retirement Engine")

    tab1, tab2, tab3 = st.tabs([
        " Retirement Dashboard",
        " User Manual & Explainer",
        " Monte Carlo Stress Test"
    ])

    with tab1:
        inp = init_inputs(config)
        render_input_tabs(inp)
        params = unpack_params(inp, sidebar_params)
        render_profile_download(profile_container, params)

        sim_results = run_simulation(params, params["target_gross_income"], return_data=True)
        if not isinstance(sim_results, dict):
            sim_results = {
                "data": [],
                "portfolio_at_retire": 0.0,
                "tot_penalties": 0.0,
                "tot_roth_conv_net": 0.0,
                "tot_rmd_overflow_net": 0.0,
                "tot_tax_living": 0.0,
                "tot_tax_roth": 0.0,
                "tot_tax_rmd": 0.0,
                "tot_tax_brokerage": 0.0,
                "tot_state_tax_retired": 0.0,
                "tot_irmaa_paid": 0.0,
                "tot_aca_paid": 0.0,
                "tot_aca_subsidy": 0.0,
                "tot_ss_received": 0.0,
                "depletion_age": "Never",
                "retire_balances_dict": {},
            }

        df = build_results_dataframe(sim_results["data"])
        render_results(df, sim_results, params)

    with tab2:
        render_manual_tab()

    with tab3:
        render_monte_carlo_tab(params)
