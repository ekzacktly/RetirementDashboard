from typing import Any, Dict

import streamlit as st

from config import GLIDE_OPTIONS, export_settings_json
from tax_engine import calc_ss_multiplier, estimate_pia


def init_inputs(config: Dict[str, Any]) -> Dict[str, Any]:
    if "inputs" not in st.session_state:
        default_p1_pia = int(estimate_pia(float(config["p1_salary"]) + float(config.get("p1_bonus", 0.0))))
        default_p2_pia = int(estimate_pia(float(config["p2_salary"]) + float(config.get("p2_bonus", 0.0))))
        st.session_state["inputs"] = {
            "num_people": str(config.get("num_people", "2 People")),
            "use_smile_model": bool(config.get("use_smile_model", True)),
            "use_cpi": bool(config.get("use_cpi", False)),
            "cpi_rate": float(config.get("cpi_rate", 2.5)),
            "use_irmaa": bool(config.get("use_irmaa", False)),
            "use_aca": bool(config.get("use_aca", False)),
            "aca_annual_premium": float(config.get("aca_annual_premium", 16000.0)),
            "aca_enforce_cliff": bool(config.get("aca_enforce_cliff", True)),
            "show_trad_401k": bool(config.get("show_trad_401k", True)),
            "show_trad_ira": bool(config.get("show_trad_ira", True)),
            "show_roth_401k": bool(config.get("show_roth_401k", True)),
            "show_roth_ira": bool(config.get("show_roth_ira", True)),
            "show_brokerage": bool(config.get("show_brokerage", True)),
            "p1_salary": float(config["p1_salary"]),
            "p1_bonus": float(config.get("p1_bonus", 0.0)),
            "p1_annual_raise": float(config.get("p1_annual_raise", 2.5)),
            "p2_salary": float(config["p2_salary"]),
            "p2_bonus": float(config.get("p2_bonus", 0.0)),
            "p2_annual_raise": float(config.get("p2_annual_raise", 2.5)),
            "current_age": int(config["current_age"]),
            "retire_age": int(config["retire_age"]),
            "target_lifespan": int(config["target_lifespan"]),
            "target_gross_income": int(config["target_gross_income"]),
            "use_ss": bool(config.get("use_ss", True)),
            "ss_payout_scenario": str(config.get("ss_payout_scenario", "100% (Scheduled Benefits)")),
            "p1_fra_benefit": int(config.get("p1_fra_benefit", default_p1_pia)),
            "p1_ss_age": int(config.get("p1_ss_age", 67)),
            "p2_fra_benefit": int(config.get("p2_fra_benefit", default_p2_pia)),
            "p2_ss_age": int(config.get("p2_ss_age", 67)),
            "asset_strategy": str(config.get("asset_strategy", "Unified Portfolio")),
            "preset_choice": "Custom Inputs",
            "pre_ret_return": float(config.get("pre_ret_return", 7.0)),
            "post_ret_return": float(config.get("post_ret_return", 4.0)),
            "unified_glide_profile": str(config.get("unified_glide_profile", "Safe (Standard TDF)")),
            "pre_ret_trad": float(config.get("pre_ret_trad", 6.0)),
            "post_ret_trad": float(config.get("post_ret_trad", 3.5)),
            "trad_glide_profile": str(config.get("trad_glide_profile", "Safe (Standard TDF)")),
            "pre_ret_roth": float(config.get("pre_ret_roth", 8.5)),
            "post_ret_roth": float(config.get("post_ret_roth", 6.0)),
            "roth_glide_profile": str(config.get("roth_glide_profile", "Delayed (Roth Heritage)")),
            "pre_ret_brok": float(config.get("pre_ret_brok", 7.5)),
            "post_ret_brok": float(config.get("post_ret_brok", 5.0)),
            "brok_glide_profile": str(config.get("brok_glide_profile", "Moderate (Taxable Bridge)")),
            "p1_trad_401k_start": float(config["p1_trad_401k_start"]),
            "p1_trad_401k_cont": float(config["p1_trad_401k_cont"]),
            "p1_trad_401k_match": float(config["p1_trad_401k_match"]),
            "p1_trad_401k_flat": float(config["p1_trad_401k_flat"]),
            "p1_trad_ira_start": float(config["p1_trad_ira_start"]),
            "p1_trad_ira_mo": float(config["p1_trad_ira_mo"]),
            "p2_trad_401k_start": float(config["p2_trad_401k_start"]),
            "p2_trad_401k_cont": float(config["p2_trad_401k_cont"]),
            "p2_trad_401k_match": float(config["p2_trad_401k_match"]),
            "p2_trad_401k_flat": float(config["p2_trad_401k_flat"]),
            "p2_trad_ira_start": float(config["p2_trad_ira_start"]),
            "p2_trad_ira_mo": float(config["p2_trad_ira_mo"]),
            "p1_roth_401k_start": float(config["p1_roth_401k_start"]),
            "p1_roth_401k_start_basis": float(config.get("p1_roth_401k_start_basis", config["p1_roth_401k_start"])),
            "p1_roth_401k_cont": float(config["p1_roth_401k_cont"]),
            "p1_roth_401k_match": float(config.get("p1_roth_401k_match", 0.0)),
            "p1_rollover_roth_at_retire": bool(config.get("p1_rollover_roth_at_retire", True)),
            "p1_roth_ira_start": float(config["p1_roth_ira_start"]),
            "p1_roth_ira_start_basis": float(config.get("p1_roth_ira_start_basis", config["p1_roth_ira_start"])),
            "p1_roth_ira_mo": float(config["p1_roth_ira_mo"]),
            "p2_roth_401k_start": float(config["p2_roth_401k_start"]),
            "p2_roth_401k_start_basis": float(config.get("p2_roth_401k_start_basis", config["p2_roth_401k_start"])),
            "p2_roth_401k_cont": float(config["p2_roth_401k_cont"]),
            "p2_roth_401k_match": float(config.get("p2_roth_401k_match", 0.0)),
            "p2_rollover_roth_at_retire": bool(config.get("p2_rollover_roth_at_retire", True)),
            "p2_roth_ira_start": float(config["p2_roth_ira_start"]),
            "p2_roth_ira_start_basis": float(config.get("p2_roth_ira_start_basis", config["p2_roth_ira_start"])),
            "p2_roth_ira_mo": float(config["p2_roth_ira_mo"]),
            "p1_brok_start": float(config["p1_brok_start"]),
            "p1_brok_start_basis": float(config.get("p1_brok_start_basis", config["p1_brok_start"])),
            "p1_brok_mo": float(config["p1_brok_mo"]),
            "p2_brok_start": float(config["p2_brok_start"]),
            "p2_brok_start_basis": float(config.get("p2_brok_start_basis", config["p2_brok_start"])),
            "p2_brok_mo": float(config["p2_brok_mo"]),
        }

    return st.session_state["inputs"]


def render_input_tabs(inp: Dict[str, Any]) -> None:
    if "active_input_tab" not in st.session_state:
        st.session_state["active_input_tab"] = None

    # ==========================================
    # DYNAMIC TOP INPUT TABS (ONE OPEN AT A TIME)
    # ==========================================
    input_tabs = [
        ("global", "⚙️ Global & Accounts"),
        ("salaries", "💵 Salaries"),
        ("macro", "🎯 Macro, SS & Returns"),
    ]
    if inp["show_trad_401k"] or inp["show_trad_ira"]:
        input_tabs.append(("pretax", "🏦 Pre-Tax (401k/IRA)"))
    if inp["show_roth_401k"] or inp["show_roth_ira"]:
        input_tabs.append(("posttax", "🛡️ Post-Tax (Roth)"))
    if inp["show_brokerage"]:
        input_tabs.append(("brokerage", "📈 Taxable (Brokerage)"))

    valid_tab_keys = [k for k, _ in input_tabs]
    if st.session_state["active_input_tab"] not in valid_tab_keys:
        st.session_state["active_input_tab"] = None

    nav_cols = st.columns(len(input_tabs))
    for idx, (tab_key, tab_label) in enumerate(input_tabs):
        is_active = st.session_state["active_input_tab"] == tab_key
        with nav_cols[idx]:
            if st.button(
                tab_label,
                key=f"nav_{tab_key}",
                type="primary" if is_active else "secondary",
                use_container_width=True
            ):
                st.session_state["active_input_tab"] = None if is_active else tab_key
                st.rerun()

    active_tab = st.session_state["active_input_tab"]
    is_single = (inp["num_people"] == "1 Person")

    if active_tab is not None:
        with st.container(border=True):
            hdr_col, close_col = st.columns([8, 1])
            with close_col:
                if st.button("✕ Close", key="close_input_tab", use_container_width=True):
                    st.session_state["active_input_tab"] = None
                    st.rerun()

            if active_tab == "global":
                with hdr_col:
                    st.subheader("Global Controls & Account Configuration")
                cfg_col1, cfg_col2 = st.columns(2)

                with cfg_col1:
                    st.markdown("**Household & Spending Rules**")
                    inp["num_people"] = st.radio(
                        "Household Setup",
                        options=["1 Person", "2 People"],
                        index=1 if inp["num_people"] == "2 People" else 0,
                        horizontal=True,
                        help="Select whether this plan models a single filer or a married couple filing jointly (MFJ)."
                    )
                    is_single = (inp["num_people"] == "1 Person")

                    inp["use_smile_model"] = st.checkbox(
                        "Use Retirement Spending Smile",
                        value=inp["use_smile_model"],
                        help="Modulates annual spending through Go-Go, Slow-Go, and Care phases to model real-world spending declines."
                    )

                    inp["use_cpi"] = st.checkbox(
                        "Model Inflation (Nominal Dollars & CPI)",
                        value=inp["use_cpi"],
                        help="Converts Real Returns to Nominal Returns, exponentially inflates spending, and indexes IRS tax brackets to prevent artificial bracket creep."
                    )

                    if inp["use_cpi"]:
                        inp["cpi_rate"] = st.number_input(
                            "CPI Inflation Rate (%)",
                            value=float(inp["cpi_rate"]),
                            step=0.1,
                            help="Expected annual inflation rate applied to the tax code and living expenses."
                        )

                    inp["use_irmaa"] = st.checkbox(
                        "Calculate Medicare IRMAA Surcharges (Age 65+)",
                        value=inp["use_irmaa"],
                        help="Evaluates your MAGI against Medicare cliffs and deducts required surcharges for Part B and Part D."
                    )

                    inp["use_aca"] = st.checkbox(
                        "Model Pre-65 ACA Healthcare & Subsidies",
                        value=inp["use_aca"],
                        help="Models ACA marketplace subsidies and out-of-pocket premiums for retired years before age 65, guiding withdrawals and Roth conversions around MAGI thresholds."
                    )

                    if inp["use_aca"]:
                        inp["aca_annual_premium"] = st.number_input(
                            "Benchmark ACA Silver Premium ($/yr)",
                            value=float(inp["aca_annual_premium"]),
                            min_value=0.0,
                            step=500.0,
                            help="Estimated unsubsidized annual benchmark Silver plan premium for your household in today's dollars before age 65."
                        )
                        inp["aca_enforce_cliff"] = st.checkbox(
                            "Enforce 400% FPL ACA Subsidy Cliff",
                            value=inp["aca_enforce_cliff"],
                            help="If checked, ACA subsidies drop to $0 above 400% of the Federal Poverty Level (statutory rule). Uncheck to model an 8.5% MAGI cap with no cliff."
                        )

                with cfg_col2:
                    st.markdown("**Active Account Types**")
                    st.caption("Toggle which accounts your household contributes to.")
                    acc_c1, acc_c2 = st.columns(2)
                    with acc_c1:
                        inp["show_trad_401k"] = st.checkbox(
                            "Traditional 401(k)",
                            value=inp["show_trad_401k"],
                            help="Include employer-sponsored Traditional 401(k) accounts in the simulation and unlock Pre-Tax input fields."
                        )
                        inp["show_trad_ira"] = st.checkbox(
                            "Traditional IRA",
                            value=inp["show_trad_ira"],
                            help="Include Traditional IRA accounts in the simulation and unlock Pre-Tax IRA input fields."
                        )
                        inp["show_brokerage"] = st.checkbox(
                            "Taxable Brokerage",
                            value=inp["show_brokerage"],
                            help="Include taxable brokerage accounts in the simulation and unlock Brokerage input fields."
                        )
                    with acc_c2:
                        inp["show_roth_401k"] = st.checkbox(
                            "Roth 401(k)",
                            value=inp["show_roth_401k"],
                            help="Include employer-sponsored Roth 401(k) accounts in the simulation and unlock Post-Tax 401(k) input fields."
                        )
                        inp["show_roth_ira"] = st.checkbox(
                            "Roth IRA",
                            value=inp["show_roth_ira"],
                            help="Include Roth IRA accounts in the simulation and unlock Post-Tax IRA input fields."
                        )

            elif active_tab == "salaries":
                with hdr_col:
                    st.subheader("Base Salaries")
                col2a, col2b = st.columns(2)

                with col2a:
                    st.markdown("**Person 1**")
                    inp["p1_salary"] = st.number_input(
                        "Person 1 Salary ($)",
                        value=float(inp["p1_salary"]),
                        step=5000.0,
                        help="Person 1's starting annual base salary used for percentage-based 401(k) contributions, matches, and working-year taxes."
                    )
                    inp["p1_bonus"] = st.number_input(
                        "Person 1 Annual Bonus ($)",
                        value=float(inp["p1_bonus"]),
                        step=1000.0,
                        help="Person 1's annual cash bonus included in working-year taxable income (excluded from percentage-based 401(k) calculations)."
                    )
                    inp["p1_annual_raise"] = st.number_input(
                        "P1 Annual Raise (%)",
                        value=float(inp["p1_annual_raise"]),
                        step=0.1,
                        help="Expected annual percentage growth applied to Person 1's base salary each working year until retirement."
                    )

                with col2b:
                    st.markdown("**Person 2**")
                    inp["p2_salary"] = st.number_input(
                        "Person 2 Salary ($)",
                        value=float(inp["p2_salary"]),
                        step=5000.0,
                        disabled=is_single,
                        help="Person 2's starting annual base salary used for percentage-based 401(k) contributions, matches, and working-year taxes."
                    )
                    inp["p2_bonus"] = st.number_input(
                        "Person 2 Annual Bonus ($)",
                        value=float(inp["p2_bonus"]),
                        step=1000.0,
                        disabled=is_single,
                        help="Person 2's annual cash bonus included in working-year taxable income (excluded from percentage-based 401(k) calculations)."
                    )
                    inp["p2_annual_raise"] = st.number_input(
                        "P2 Annual Raise (%)",
                        value=float(inp["p2_annual_raise"]),
                        step=0.1,
                        disabled=is_single,
                        help="Expected annual percentage growth applied to Person 2's base salary each working year until retirement."
                    )

            elif active_tab == "macro":
                with hdr_col:
                    st.subheader("Macro Assumptions, Social Security & Returns")
                mac1, mac2, mac3, mac4 = st.columns(4)
                with mac1:
                    inp["current_age"] = int(st.number_input(
                        "Current Age",
                        value=int(inp["current_age"]),
                        step=1,
                        help="Starting age for the simulation; accumulation begins in this year."
                    ))
                with mac2:
                    inp["retire_age"] = int(st.number_input(
                        "Retirement Age",
                        value=int(inp["retire_age"]),
                        step=1,
                        help="Age when salary contributions stop, Roth 401(k) rollovers trigger (if enabled), and retirement withdrawals begin."
                    ))
                with mac3:
                    inp["target_lifespan"] = int(st.number_input(
                        "Target Lifespan",
                        value=int(inp["target_lifespan"]),
                        step=1,
                        help="Final age modeled in the simulation and the horizon used to levelize pre-tax drawdowns and test solvency."
                    ))
                with mac4:
                    inp["target_gross_income"] = int(
                        st.number_input(
                            "Target Gross Ret. Spend ($)",
                            value=int(inp["target_gross_income"]),
                            step=5000,
                            help="Baseline annual pre-tax retirement income target; Year 0 federal and state taxes are deducted to set your baseline net spending need."
                        )
                    )

                macro_left, macro_right = st.columns(2)

                with macro_left:
                    st.markdown("#### Social Security Benefits")
                    inp["use_ss"] = st.checkbox(
                        "Enable Social Security Modeling",
                        value=inp["use_ss"],
                        help="Include estimated Social Security retirement benefits in cash flow and provisional-income tax calculations."
                    )

                    if inp["use_ss"]:
                        ss_opts = [
                            "100% (Scheduled Benefits)",
                            "78% (2032 SSA Depletion Cut)",
                            "74% (2032 CBO Depletion Cut)"
                        ]
                        inp["ss_payout_scenario"] = st.selectbox(
                            "Benefit Payout Projection",
                            ss_opts,
                            index=ss_opts.index(inp["ss_payout_scenario"]) if inp["ss_payout_scenario"] in ss_opts else 0,
                            help="Scales scheduled Social Security benefits to stress-test projected trust-fund depletion cuts (100%, 78%, or 74%)."
                        )
                        ss_mult_preview = 1.0 if "100%" in inp["ss_payout_scenario"] else (
                            0.78 if "78%" in inp["ss_payout_scenario"] else 0.74
                        )

                        ss_c1, ss_c2 = st.columns(2)
                        with ss_c1:
                            inp["p1_fra_benefit"] = int(
                                st.number_input(
                                    "P1 FRA Base ($/mo)",
                                    value=int(inp["p1_fra_benefit"]),
                                    step=100,
                                    help="Person 1's estimated monthly Social Security benefit at Full Retirement Age (age 67) in today's dollars."
                                )
                            )
                            inp["p1_ss_age"] = st.slider(
                                "P1 Claiming Age",
                                62,
                                70,
                                int(inp["p1_ss_age"]),
                                help="Age when Person 1 starts claiming Social Security (62 reduces benefits, 67 pays 100% of FRA, and 70 maximizes delayed credits)."
                            )
                            p1_final_mo = inp["p1_fra_benefit"] * calc_ss_multiplier(inp["p1_ss_age"]) * ss_mult_preview
                        with ss_c2:
                            if not is_single:
                                inp["p2_fra_benefit"] = int(
                                    st.number_input(
                                        "P2 FRA Base ($/mo)",
                                        value=int(inp["p2_fra_benefit"]),
                                        step=100,
                                        help="Person 2's estimated monthly Social Security benefit at Full Retirement Age (age 67) in today's dollars."
                                    )
                                )
                                inp["p2_ss_age"] = st.slider(
                                    "P2 Claiming Age",
                                    62,
                                    70,
                                    int(inp["p2_ss_age"]),
                                    help="Age when Person 2 starts claiming Social Security (62 reduces benefits, 67 pays 100% of FRA, and 70 maximizes delayed credits)."
                                )
                                p2_final_mo = inp["p2_fra_benefit"] * calc_ss_multiplier(inp["p2_ss_age"]) * ss_mult_preview
                            else:
                                p2_final_mo = 0.0

                        st.info(f"**Combined Initial Benefit:** \\${p1_final_mo + p2_final_mo:,.0f} / mo")

                with macro_right:
                    st.markdown("#### Investment Returns & Asset Location")
                    inp["asset_strategy"] = st.radio(
                        "Return Assumption Strategy",
                        ["Unified Portfolio", "Asset Location (By Tax Bucket)"],
                        index=0 if inp["asset_strategy"] == "Unified Portfolio" else 1,
                        horizontal=True,
                        help="Choose between one uniform return/glide path across all accounts or separate assumptions for Pre-Tax, Roth, and Taxable buckets."
                    )

                    preset_opts = [
                        "Custom Inputs",
                        "Aggressive (100% Equities Everywhere)",
                        "Standard Lifecycle (TDF & Taxable Bridge)"
                    ]
                    new_preset = st.selectbox(
                        "Quick Load Presets",
                        preset_opts,
                        index=preset_opts.index(inp["preset_choice"]) if inp["preset_choice"] in preset_opts else 0,
                        help="Applies a pre-configured set of pre/post-retirement returns and glide profiles across your portfolio."
                    )
                    if new_preset != inp["preset_choice"]:
                        inp["preset_choice"] = new_preset
                        if new_preset == "Aggressive (100% Equities Everywhere)":
                            inp.update({
                                "pre_ret_return": 7.5, "post_ret_return": 7.0,
                                "unified_glide_profile": "Delayed (Roth Heritage)",
                                "pre_ret_trad": 7.5, "post_ret_trad": 7.0,
                                "trad_glide_profile": "Delayed (Roth Heritage)",
                                "pre_ret_roth": 7.5, "post_ret_roth": 7.0,
                                "roth_glide_profile": "Delayed (Roth Heritage)",
                                "pre_ret_brok": 7.5, "post_ret_brok": 7.0,
                                "brok_glide_profile": "Delayed (Roth Heritage)",
                            })
                        elif new_preset == "Standard Lifecycle (TDF & Taxable Bridge)":
                            inp.update({
                                "pre_ret_return": 7.0, "post_ret_return": 4.5,
                                "unified_glide_profile": "Safe (Standard TDF)",
                                "pre_ret_trad": 6.5, "post_ret_trad": 3.5,
                                "trad_glide_profile": "Safe (Standard TDF)",
                                "pre_ret_roth": 7.5, "post_ret_roth": 6.0,
                                "roth_glide_profile": "Delayed (Roth Heritage)",
                                "pre_ret_brok": 7.0, "post_ret_brok": 4.5,
                                "brok_glide_profile": "Moderate (Taxable Bridge)",
                            })

                    if inp["asset_strategy"] == "Unified Portfolio":
                        u_c1, u_c2, u_c3 = st.columns(3)
                        with u_c1:
                            inp["pre_ret_return"] = st.number_input(
                                "Pre-Ret Return (%)",
                                value=float(inp["pre_ret_return"]),
                                step=0.1,
                                help="Annual real return assumed during accumulation before the glide path shifts toward post-retirement returns."
                            )
                        with u_c2:
                            inp["post_ret_return"] = st.number_input(
                                "Post-Ret Return (%)",
                                value=float(inp["post_ret_return"]),
                                step=0.1,
                                help="Target annual real return once the glide path finishes shifting into your retirement allocation."
                            )
                        with u_c3:
                            inp["unified_glide_profile"] = st.selectbox(
                                "Glide Profile",
                                GLIDE_OPTIONS,
                                index=GLIDE_OPTIONS.index(inp["unified_glide_profile"]),
                                help="Controls how returns transition from Pre-Ret to Post-Ret around retirement (Safe: -25 to +7 yrs; Moderate: -15 to +10 yrs; Delayed: 0 to +20 yrs; No Glide: abrupt shift)."
                            )
                    else:
                        al1, al2, al3 = st.columns(3)
                        with al1:
                            st.markdown("**Pre-Tax (Trad)**")
                            inp["pre_ret_trad"] = st.number_input(
                                "Pre-Ret (%) ",
                                value=float(inp["pre_ret_trad"]),
                                step=0.1,
                                help="Annual real return assumed for Pre-Tax (Traditional 401k/IRA) assets prior to the glide transition."
                            )
                            inp["post_ret_trad"] = st.number_input(
                                "Post-Ret (%) ",
                                value=float(inp["post_ret_trad"]),
                                step=0.1,
                                help="Target annual real return for Pre-Tax (Traditional 401k/IRA) assets after the glide transition completes."
                            )
                            inp["trad_glide_profile"] = st.selectbox(
                                "Trad Glide",
                                GLIDE_OPTIONS,
                                index=GLIDE_OPTIONS.index(inp["trad_glide_profile"]),
                                help="Glide schedule transitioning Pre-Tax returns from Pre-Ret to Post-Ret around retirement age."
                            )
                        with al2:
                            st.markdown("**Post-Tax (Roth)**")
                            inp["pre_ret_roth"] = st.number_input(
                                "Pre-Ret (%)  ",
                                value=float(inp["pre_ret_roth"]),
                                step=0.1,
                                help="Annual real return assumed for Post-Tax (Roth 401k/IRA) assets prior to the glide transition."
                            )
                            inp["post_ret_roth"] = st.number_input(
                                "Post-Ret (%)  ",
                                value=float(inp["post_ret_roth"]),
                                step=0.1,
                                help="Target annual real return for Post-Tax (Roth 401k/IRA) assets after the glide transition completes."
                            )
                            inp["roth_glide_profile"] = st.selectbox(
                                "Roth Glide",
                                GLIDE_OPTIONS,
                                index=GLIDE_OPTIONS.index(inp["roth_glide_profile"]),
                                help="Glide schedule transitioning Roth returns from Pre-Ret to Post-Ret around retirement age."
                            )
                        with al3:
                            st.markdown("**Taxable (Brok)**")
                            inp["pre_ret_brok"] = st.number_input(
                                "Pre-Ret (%)   ",
                                value=float(inp["pre_ret_brok"]),
                                step=0.1,
                                help="Annual real return assumed for Taxable Brokerage assets prior to the glide transition."
                            )
                            inp["post_ret_brok"] = st.number_input(
                                "Post-Ret (%)   ",
                                value=float(inp["post_ret_brok"]),
                                step=0.1,
                                help="Target annual real return for Taxable Brokerage assets after the glide transition completes."
                            )
                            inp["brok_glide_profile"] = st.selectbox(
                                "Brok Glide",
                                GLIDE_OPTIONS,
                                index=GLIDE_OPTIONS.index(inp["brok_glide_profile"]),
                                help="Glide schedule transitioning Taxable Brokerage returns from Pre-Ret to Post-Ret around retirement age."
                            )

            elif active_tab == "pretax":
                with hdr_col:
                    st.subheader("Pre-Tax Accounts (Traditional 401k & IRA)")
                col3a, col3b = st.columns(2)
                with col3a:
                    st.markdown("**Person 1**")
                    if inp["show_trad_401k"]:
                        inp["p1_trad_401k_start"] = st.number_input(
                            "P1 Trad 401(k) Start Bal",
                            value=float(inp["p1_trad_401k_start"]),
                            step=10000.0,
                            help="Person 1's current Traditional 401(k) balance at the start of the simulation."
                        )
                        inp["p1_trad_401k_cont"] = st.number_input(
                            "P1 Trad 401(k) Contrib (%)",
                            value=float(inp["p1_trad_401k_cont"]),
                            step=1.0,
                            help="Percentage of Person 1's base salary contributed pre-tax to a Traditional 401(k) each working year."
                        )
                        inp["p1_trad_401k_match"] = st.number_input(
                            "P1 Trad 401(k) Match (%)",
                            value=float(inp["p1_trad_401k_match"]),
                            step=1.0,
                            help="Employer matching contribution to Person 1's Traditional 401(k) as a percentage of base salary."
                        )
                        inp["p1_trad_401k_flat"] = st.number_input(
                            "P1 401(k) Flat Bonus/Yr ($)",
                            value=float(inp["p1_trad_401k_flat"]),
                            step=1000.0,
                            help="Fixed annual employer contribution (e.g., profit-sharing or safe-harbor) added to Person 1's Traditional 401(k) each working year."
                        )
                    if inp["show_trad_ira"]:
                        inp["p1_trad_ira_start"] = st.number_input(
                            "P1 Trad IRA Start Bal",
                            value=float(inp["p1_trad_ira_start"]),
                            step=5000.0,
                            help="Person 1's current Traditional IRA balance at the start of the simulation."
                        )
                        inp["p1_trad_ira_mo"] = st.number_input(
                            "P1 Trad IRA Monthly ($)",
                            value=float(inp["p1_trad_ira_mo"]),
                            step=100.0,
                            help="Person 1's monthly pre-tax contribution to a Traditional IRA during working years."
                        )

                with col3b:
                    st.markdown("**Person 2**")
                    if inp["show_trad_401k"]:
                        inp["p2_trad_401k_start"] = st.number_input(
                            "P2 Trad 401(k) Start Bal",
                            value=float(inp["p2_trad_401k_start"]),
                            step=10000.0,
                            disabled=is_single,
                            help="Person 2's current Traditional 401(k) balance at the start of the simulation."
                        )
                        inp["p2_trad_401k_cont"] = st.number_input(
                            "P2 Trad 401(k) Contrib (%)",
                            value=float(inp["p2_trad_401k_cont"]),
                            step=1.0,
                            disabled=is_single,
                            help="Percentage of Person 2's base salary contributed pre-tax to a Traditional 401(k) each working year."
                        )
                        inp["p2_trad_401k_match"] = st.number_input(
                            "P2 Trad 401(k) Match (%)",
                            value=float(inp["p2_trad_401k_match"]),
                            step=1.0,
                            disabled=is_single,
                            help="Employer matching contribution to Person 2's Traditional 401(k) as a percentage of base salary."
                        )
                        inp["p2_trad_401k_flat"] = st.number_input(
                            "P2 401(k) Flat Bonus/Yr ($)",
                            value=float(inp["p2_trad_401k_flat"]),
                            step=1000.0,
                            disabled=is_single,
                            help="Fixed annual employer contribution (e.g., profit-sharing or safe-harbor) added to Person 2's Traditional 401(k) each working year."
                        )
                    if inp["show_trad_ira"]:
                        inp["p2_trad_ira_start"] = st.number_input(
                            "P2 Trad IRA Start Bal",
                            value=float(inp["p2_trad_ira_start"]),
                            step=5000.0,
                            disabled=is_single,
                            help="Person 2's current Traditional IRA balance at the start of the simulation."
                        )
                        inp["p2_trad_ira_mo"] = st.number_input(
                            "P2 Trad IRA Monthly ($)",
                            value=float(inp["p2_trad_ira_mo"]),
                            step=100.0,
                            disabled=is_single,
                            help="Person 2's monthly pre-tax contribution to a Traditional IRA during working years."
                        )

            elif active_tab == "posttax":
                with hdr_col:
                    st.subheader("Post-Tax Accounts (Roth 401k & IRA)")
                col4a, col4b = st.columns(2)
                with col4a:
                    st.markdown("**Person 1**")
                    if inp["show_roth_401k"]:
                        inp["p1_roth_401k_start"] = st.number_input(
                            "P1 Roth 401(k) Start Bal",
                            value=float(inp["p1_roth_401k_start"]),
                            step=5000.0,
                            help="Person 1's current Roth 401(k) balance at the start of the simulation."
                        )
                        inp["p1_roth_401k_start_basis"] = st.number_input(
                            "P1 Roth 401(k) Contrib Basis ($)",
                            value=float(inp["p1_roth_401k_start_basis"]),
                            min_value=0.0,
                            step=5000.0,
                            help="Portion of Person 1's starting Roth 401(k) balance from original contributions (rolls into Roth IRA contribution basis at retirement if rollover is enabled)."
                        )
                        inp["p1_roth_401k_cont"] = st.number_input(
                            "P1 Roth 401(k) Contrib (%)",
                            value=float(inp["p1_roth_401k_cont"]),
                            step=1.0,
                            help="Percentage of Person 1's base salary contributed after-tax to a Roth 401(k) each working year."
                        )
                        inp["p1_roth_401k_match"] = st.number_input(
                            "P1 Roth 401(k) Match (%)",
                            value=float(inp["p1_roth_401k_match"]),
                            step=1.0,
                            help="Employer matching contribution to Person 1's Roth 401(k) as a percentage of base salary (included in taxable wages in monthly tax estimates)."
                        )
                        inp["p1_rollover_roth_at_retire"] = st.checkbox(
                            "Roll P1 Roth 401(k) into Roth IRA at Retirement",
                            value=bool(inp["p1_rollover_roth_at_retire"]),
                            help="Automatically transfers Person 1's Roth 401(k) balance and contribution basis into their Roth IRA at retirement age."
                        )
                    if inp["show_roth_ira"]:
                        inp["p1_roth_ira_start"] = st.number_input(
                            "P1 Roth IRA Start Bal",
                            value=float(inp["p1_roth_ira_start"]),
                            step=5000.0,
                            help="Person 1's current Roth IRA balance at the start of the simulation."
                        )
                        inp["p1_roth_ira_start_basis"] = st.number_input(
                            "P1 Roth IRA Contrib Basis ($)",
                            value=float(inp["p1_roth_ira_start_basis"]),
                            min_value=0.0,
                            step=5000.0,
                            help="Portion of Person 1's starting Roth IRA balance from original contributions, which can be withdrawn tax- and penalty-free at any age."
                        )
                        inp["p1_roth_ira_mo"] = st.number_input(
                            "P1 Roth IRA Monthly ($)",
                            value=float(inp["p1_roth_ira_mo"]),
                            step=100.0,
                            help="Person 1's monthly after-tax contribution to a Roth IRA during working years (adds dollar-for-dollar to Roth IRA basis)."
                        )

                with col4b:
                    st.markdown("**Person 2**")
                    if inp["show_roth_401k"]:
                        inp["p2_roth_401k_start"] = st.number_input(
                            "P2 Roth 401(k) Start Bal",
                            value=float(inp["p2_roth_401k_start"]),
                            step=5000.0,
                            disabled=is_single,
                            help="Person 2's current Roth 401(k) balance at the start of the simulation."
                        )
                        inp["p2_roth_401k_start_basis"] = st.number_input(
                            "P2 Roth 401(k) Contrib Basis ($)",
                            value=float(inp["p2_roth_401k_start_basis"]),
                            min_value=0.0,
                            step=5000.0,
                            disabled=is_single,
                            help="Portion of Person 2's starting Roth 401(k) balance from original contributions (rolls into Roth IRA contribution basis at retirement if rollover is enabled)."
                        )
                        inp["p2_roth_401k_cont"] = st.number_input(
                            "P2 Roth 401(k) Contrib (%)",
                            value=float(inp["p2_roth_401k_cont"]),
                            step=1.0,
                            disabled=is_single,
                            help="Percentage of Person 2's base salary contributed after-tax to a Roth 401(k) each working year."
                        )
                        inp["p2_roth_401k_match"] = st.number_input(
                            "P2 Roth 401(k) Match (%)",
                            value=float(inp["p2_roth_401k_match"]),
                            step=1.0,
                            disabled=is_single,
                            help="Employer matching contribution to Person 2's Roth 401(k) as a percentage of base salary (included in taxable wages in monthly tax estimates)."
                        )
                        inp["p2_rollover_roth_at_retire"] = st.checkbox(
                            "Roll P2 Roth 401(k) into Roth IRA at Retirement",
                            value=bool(inp["p2_rollover_roth_at_retire"]),
                            disabled=is_single,
                            help="Automatically transfers Person 2's Roth 401(k) balance and contribution basis into their Roth IRA at retirement age."
                        )
                    if inp["show_roth_ira"]:
                        inp["p2_roth_ira_start"] = st.number_input(
                            "P2 Roth IRA Start Bal",
                            value=float(inp["p2_roth_ira_start"]),
                            step=5000.0,
                            disabled=is_single,
                            help="Person 2's current Roth IRA balance at the start of the simulation."
                        )
                        inp["p2_roth_ira_start_basis"] = st.number_input(
                            "P2 Roth IRA Contrib Basis ($)",
                            value=float(inp["p2_roth_ira_start_basis"]),
                            min_value=0.0,
                            step=5000.0,
                            disabled=is_single,
                            help="Portion of Person 2's starting Roth IRA balance from original contributions, which can be withdrawn tax- and penalty-free at any age."
                        )
                        inp["p2_roth_ira_mo"] = st.number_input(
                            "P2 Roth IRA Monthly ($)",
                            value=float(inp["p2_roth_ira_mo"]),
                            step=100.0,
                            disabled=is_single,
                            help="Person 2's monthly after-tax contribution to a Roth IRA during working years (adds dollar-for-dollar to Roth IRA basis)."
                        )

            elif active_tab == "brokerage":
                with hdr_col:
                    st.subheader("Taxable Accounts (Brokerage)")
                col5a, col5b = st.columns(2)
                with col5a:
                    st.markdown("**Person 1**")
                    inp["p1_brok_start"] = st.number_input(
                        "P1 Brokerage Start Bal",
                        value=float(inp["p1_brok_start"]),
                        step=5000.0,
                        help="Person 1's current taxable brokerage market value at the start of the simulation."
                    )
                    inp["p1_brok_start_basis"] = st.number_input(
                        "P1 Brokerage Cost Basis ($)",
                        value=float(inp["p1_brok_start_basis"]),
                        min_value=0.0,
                        step=5000.0,
                        help="Cost basis of Person 1's starting brokerage balance; gains above basis are taxed as long-term capital gains when withdrawn."
                    )
                    inp["p1_brok_mo"] = st.number_input(
                        "P1 Brokerage Monthly ($)",
                        value=float(inp["p1_brok_mo"]),
                        step=100.0,
                        help="Person 1's monthly contribution to a taxable brokerage account during working years, adding dollar-for-dollar to cost basis."
                    )
                with col5b:
                    st.markdown("**Person 2**")
                    inp["p2_brok_start"] = st.number_input(
                        "P2 Brokerage Start Bal",
                        value=float(inp["p2_brok_start"]),
                        step=5000.0,
                        disabled=is_single,
                        help="Person 2's current taxable brokerage market value at the start of the simulation."
                    )
                    inp["p2_brok_start_basis"] = st.number_input(
                        "P2 Brokerage Cost Basis ($)",
                        value=float(inp["p2_brok_start_basis"]),
                        min_value=0.0,
                        step=5000.0,
                        disabled=is_single,
                        help="Cost basis of Person 2's starting brokerage balance; gains above basis are taxed as long-term capital gains when withdrawn."
                    )
                    inp["p2_brok_mo"] = st.number_input(
                        "P2 Brokerage Monthly ($)",
                        value=float(inp["p2_brok_mo"]),
                        step=100.0,
                        disabled=is_single,
                        help="Person 2's monthly contribution to a taxable brokerage account during working years, adding dollar-for-dollar to cost basis."
                    )


def unpack_params(inp: Dict[str, Any], sidebar_params: Dict[str, Any]) -> Dict[str, Any]:
    num_people_choice = inp["num_people"]
    is_single = (num_people_choice == "1 Person")
    use_smile_model = inp["use_smile_model"]
    use_cpi = inp["use_cpi"]
    cpi_rate = (inp["cpi_rate"] / 100.0) if use_cpi else 0.0
    use_irmaa = inp["use_irmaa"]
    use_aca = bool(inp["use_aca"])
    aca_annual_premium = float(inp["aca_annual_premium"])
    aca_enforce_cliff = bool(inp["aca_enforce_cliff"])

    show_trad_401k = inp["show_trad_401k"]
    show_trad_ira = inp["show_trad_ira"]
    show_roth_401k = inp["show_roth_401k"]
    show_roth_ira = inp["show_roth_ira"]
    show_brokerage = inp["show_brokerage"]

    p1_salary = float(inp["p1_salary"])
    p1_bonus = float(inp["p1_bonus"])
    p1_annual_raise = float(inp["p1_annual_raise"]) / 100.0
    p2_salary = float(inp["p2_salary"]) if not is_single else 0.0
    p2_bonus = float(inp["p2_bonus"]) if not is_single else 0.0
    p2_annual_raise = (float(inp["p2_annual_raise"]) / 100.0) if not is_single else 0.0

    current_age = int(inp["current_age"])
    retire_age = int(inp["retire_age"])
    target_lifespan = int(inp["target_lifespan"])
    target_gross_income = int(inp["target_gross_income"])

    use_ss = bool(inp["use_ss"])
    ss_payout_scenario = inp["ss_payout_scenario"] if use_ss else "100% (Scheduled Benefits)"
    ss_multiplier_base = (
        (1.0 if "100%" in ss_payout_scenario else (0.78 if "78%" in ss_payout_scenario else 0.74))
        if use_ss else 0.0
    )
    p1_fra_benefit = float(inp["p1_fra_benefit"]) if use_ss else 0.0
    p1_ss_age = int(inp["p1_ss_age"]) if use_ss else 67
    p2_fra_benefit = float(inp["p2_fra_benefit"]) if (use_ss and not is_single) else 0.0
    p2_ss_age = int(inp["p2_ss_age"]) if (use_ss and not is_single) else 67

    asset_strategy = inp["asset_strategy"]
    if asset_strategy == "Unified Portfolio":
        pre_ret_return = float(inp["pre_ret_return"]) / 100.0
        post_ret_return = float(inp["post_ret_return"]) / 100.0
        unified_glide_profile = inp["unified_glide_profile"]
        pre_ret_trad = pre_ret_roth = pre_ret_brok = pre_ret_return
        post_ret_trad = post_ret_roth = post_ret_brok = post_ret_return
        trad_glide_profile = roth_glide_profile = brok_glide_profile = unified_glide_profile
    else:
        pre_ret_trad = float(inp["pre_ret_trad"]) / 100.0
        post_ret_trad = float(inp["post_ret_trad"]) / 100.0
        trad_glide_profile = inp["trad_glide_profile"]
        pre_ret_roth = float(inp["pre_ret_roth"]) / 100.0
        post_ret_roth = float(inp["post_ret_roth"]) / 100.0
        roth_glide_profile = inp["roth_glide_profile"]
        pre_ret_brok = float(inp["pre_ret_brok"]) / 100.0
        post_ret_brok = float(inp["post_ret_brok"]) / 100.0
        brok_glide_profile = inp["brok_glide_profile"]
        pre_ret_return = pre_ret_trad
        post_ret_return = post_ret_trad
        unified_glide_profile = trad_glide_profile

    params: Dict[str, Any] = {
        **sidebar_params,
        "num_people_choice": num_people_choice,
        "is_single": is_single,
        "use_smile_model": use_smile_model,
        "use_cpi": use_cpi,
        "cpi_rate": cpi_rate,
        "use_irmaa": use_irmaa,
        "use_aca": use_aca,
        "aca_annual_premium": aca_annual_premium,
        "aca_enforce_cliff": aca_enforce_cliff,
        "show_trad_401k": show_trad_401k,
        "show_trad_ira": show_trad_ira,
        "show_roth_401k": show_roth_401k,
        "show_roth_ira": show_roth_ira,
        "show_brokerage": show_brokerage,
        "p1_salary": p1_salary,
        "p1_bonus": p1_bonus,
        "p1_annual_raise": p1_annual_raise,
        "p2_salary": p2_salary,
        "p2_bonus": p2_bonus,
        "p2_annual_raise": p2_annual_raise,
        "current_age": current_age,
        "retire_age": retire_age,
        "target_lifespan": target_lifespan,
        "target_gross_income": target_gross_income,
        "use_ss": use_ss,
        "ss_payout_scenario": ss_payout_scenario,
        "ss_multiplier_base": ss_multiplier_base,
        "p1_fra_benefit": p1_fra_benefit,
        "p1_ss_age": p1_ss_age,
        "p2_fra_benefit": p2_fra_benefit,
        "p2_ss_age": p2_ss_age,
        "asset_strategy": asset_strategy,
        "pre_ret_return": pre_ret_return,
        "post_ret_return": post_ret_return,
        "unified_glide_profile": unified_glide_profile,
        "pre_ret_trad": pre_ret_trad,
        "post_ret_trad": post_ret_trad,
        "trad_glide_profile": trad_glide_profile,
        "pre_ret_roth": pre_ret_roth,
        "post_ret_roth": post_ret_roth,
        "roth_glide_profile": roth_glide_profile,
        "pre_ret_brok": pre_ret_brok,
        "post_ret_brok": post_ret_brok,
        "brok_glide_profile": brok_glide_profile,
        "p1_trad_401k_start": float(inp["p1_trad_401k_start"]) if show_trad_401k else 0.0,
        "p1_trad_401k_cont": (float(inp["p1_trad_401k_cont"]) / 100.0) if show_trad_401k else 0.0,
        "p1_trad_401k_match": (float(inp["p1_trad_401k_match"]) / 100.0) if show_trad_401k else 0.0,
        "p1_trad_401k_flat": float(inp["p1_trad_401k_flat"]) if show_trad_401k else 0.0,
        "p1_trad_ira_start": float(inp["p1_trad_ira_start"]) if show_trad_ira else 0.0,
        "p1_trad_ira_mo": float(inp["p1_trad_ira_mo"]) if show_trad_ira else 0.0,
        "p2_trad_401k_start": float(inp["p2_trad_401k_start"]) if (show_trad_401k and not is_single) else 0.0,
        "p2_trad_401k_cont": (float(inp["p2_trad_401k_cont"]) / 100.0) if (show_trad_401k and not is_single) else 0.0,
        "p2_trad_401k_match": (float(inp["p2_trad_401k_match"]) / 100.0) if (show_trad_401k and not is_single) else 0.0,
        "p2_trad_401k_flat": float(inp["p2_trad_401k_flat"]) if (show_trad_401k and not is_single) else 0.0,
        "p2_trad_ira_start": float(inp["p2_trad_ira_start"]) if (show_trad_ira and not is_single) else 0.0,
        "p2_trad_ira_mo": float(inp["p2_trad_ira_mo"]) if (show_trad_ira and not is_single) else 0.0,
        "p1_roth_401k_start": float(inp["p1_roth_401k_start"]) if show_roth_401k else 0.0,
        "p1_roth_401k_start_basis": float(inp["p1_roth_401k_start_basis"]) if show_roth_401k else 0.0,
        "p1_roth_401k_cont": (float(inp["p1_roth_401k_cont"]) / 100.0) if show_roth_401k else 0.0,
        "p1_roth_401k_match": (float(inp["p1_roth_401k_match"]) / 100.0) if show_roth_401k else 0.0,
        "p1_rollover_roth_at_retire": bool(inp["p1_rollover_roth_at_retire"]) if show_roth_401k else False,
        "p1_roth_ira_start": float(inp["p1_roth_ira_start"]) if show_roth_ira else 0.0,
        "p1_roth_ira_start_basis": float(inp["p1_roth_ira_start_basis"]) if show_roth_ira else 0.0,
        "p1_roth_ira_mo": float(inp["p1_roth_ira_mo"]) if show_roth_ira else 0.0,
        "p2_roth_401k_start": float(inp["p2_roth_401k_start"]) if (show_roth_401k and not is_single) else 0.0,
        "p2_roth_401k_start_basis": float(inp["p2_roth_401k_start_basis"]) if (show_roth_401k and not is_single) else 0.0,
        "p2_roth_401k_cont": (float(inp["p2_roth_401k_cont"]) / 100.0) if (show_roth_401k and not is_single) else 0.0,
        "p2_roth_401k_match": (float(inp["p2_roth_401k_match"]) / 100.0) if (show_roth_401k and not is_single) else 0.0,
        "p2_rollover_roth_at_retire": bool(inp["p2_rollover_roth_at_retire"]) if (show_roth_401k and not is_single) else False,
        "p2_roth_ira_start": float(inp["p2_roth_ira_start"]) if (show_roth_ira and not is_single) else 0.0,
        "p2_roth_ira_start_basis": float(inp["p2_roth_ira_start_basis"]) if (show_roth_ira and not is_single) else 0.0,
        "p2_roth_ira_mo": float(inp["p2_roth_ira_mo"]) if (show_roth_ira and not is_single) else 0.0,
        "p1_brok_start": float(inp["p1_brok_start"]) if show_brokerage else 0.0,
        "p1_brok_start_basis": float(inp["p1_brok_start_basis"]) if show_brokerage else 0.0,
        "p1_brok_mo": float(inp["p1_brok_mo"]) if show_brokerage else 0.0,
        "p2_brok_start": float(inp["p2_brok_start"]) if (show_brokerage and not is_single) else 0.0,
        "p2_brok_start_basis": float(inp["p2_brok_start_basis"]) if (show_brokerage and not is_single) else 0.0,
        "p2_brok_mo": float(inp["p2_brok_mo"]) if (show_brokerage and not is_single) else 0.0,
    }
    return params


def render_profile_download(profile_container: Any, params: Dict[str, Any]) -> None:
    json_export = export_settings_json(params)
    profile_container.download_button(
        label=" Save Current Profile",
        data=json_export,
        file_name="my_profile.json",
        mime="application/json",
        help="Click to save all current inputs, state selections, and settings into a standardized configuration file."
    )
