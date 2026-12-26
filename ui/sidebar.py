import json
import sys
import uuid
from typing import Any, Dict, Tuple

import streamlit as st

from config import (
    RET_EXEMPT_STATES,
    US_STATES,
    ZERO_TAX_STATES,
    load_local_profile,
    normalize_profile_config,
)


def render_sidebar(base_dir: str) -> Tuple[Any, Dict[str, Any], Dict[str, Any]]:
    if "uploader_key" not in st.session_state:
        st.session_state["uploader_key"] = str(uuid.uuid4())

    if "bypass_local" not in st.session_state:
        st.session_state["bypass_local"] = False

    # 1. Local Command-Line Profile Parsing
    config, _ = load_local_profile(base_dir, sys.argv, bypass_local=st.session_state["bypass_local"])

    # SIDEBAR: PROFILE MANAGEMENT & LOCATION SETTINGS
    profile_container = st.sidebar.container()
    with profile_container:
        st.header(" Profile Management")
        uploaded_file = st.file_uploader(
            "Upload my_profile.json",
            type=["json"],
            key=st.session_state["uploader_key"],
            help="Select a previously exported my_profile.json file to configure all parameters."
        )

        if uploaded_file is not None and not isinstance(uploaded_file, list):
            try:
                file_content = uploaded_file.getvalue().decode("utf-8")
                ui_config = normalize_profile_config(json.loads(file_content))
                config.update(ui_config)
                upload_sig = f"{uploaded_file.name}:{uploaded_file.size}"
                if st.session_state.get("last_upload_sig") != upload_sig:
                    st.session_state.pop("inputs", None)
                    st.session_state["last_upload_sig"] = upload_sig
                st.success("Profile successfully applied!")
            except Exception as e:
                st.error(f"Failed to read JSON file: {e}")

        if st.button(
            " Revert to Defaults",
            help="Clear all custom inputs and loaded profiles to instantly revert back to the generic baseline couple."
        ):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.session_state["uploader_key"] = str(uuid.uuid4())
            st.session_state["bypass_local"] = True
            st.rerun()

    st.sidebar.markdown("---")
    st.sidebar.header(" State & Local Taxes")

    default_state = str(config.get("state", "Pennsylvania"))
    if default_state not in US_STATES:
        default_state = "Pennsylvania"

    state_choice = st.sidebar.selectbox(
        "State of Residence",
        US_STATES,
        index=US_STATES.index(default_state),
        help="Determines specific state income tax rules applied to wages and retirement."
    )

    if state_choice in ZERO_TAX_STATES:
        state_tax_rate = 0.0
        state_exempts_ret = True
        local_tax_rate = 0.0
    else:
        if state_choice != config.get("state"):
            default_rate = 3.07 if state_choice == "Pennsylvania" else (4.95 if state_choice == "Illinois" else 5.0)
            default_exempt = state_choice in RET_EXEMPT_STATES
        else:
            default_rate = float(config.get("state_tax_rate", 5.0))
            default_exempt = bool(config.get("state_exempts_ret", False))

        state_tax_rate = st.sidebar.number_input(
            "Effective State Income Tax (%)",
            value=default_rate,
            step=0.1,
            help="Flat or progressive tax rate applied to state taxable income."
        )

        state_exempts_ret = st.sidebar.checkbox(
            "State Exempts Retirement Income",
            value=default_exempt,
            help="If checked, distributions from Pre-Tax 401(k)s and IRAs are exempt from state income tax."
        )

        local_tax_rate = st.sidebar.number_input(
            "Local Earned Income Tax (EIT) (%)",
            value=float(config.get("local_tax_rate", 1.0)),
            step=0.1,
            help="Local municipality tax applied exclusively to working wages."
        )

    state_tax_decimal = state_tax_rate / 100.0
    local_tax_decimal = local_tax_rate / 100.0

    st.sidebar.markdown("---")
    st.sidebar.header("⚙️ Statutory Age Limits")

    rmd_start_age = st.sidebar.number_input(
        "RMD Start Age",
        value=int(config.get("rmd_start_age", 75)),
        step=1,
        help="Age when mandatory IRS distributions start from pre-tax accounts (Currently age 75 per SECURE 2.0)."
    )

    penalty_age = st.sidebar.number_input(
        "Early Withdrawal Penalty Age",
        value=int(config.get("penalty_age", 60)),
        step=1,
        help="Age when the 10% IRS early withdrawal penalty drops off (Typically 59.5, rounded to 60, or 55 for Rule of 55)."
    )

    penalty_pct = st.sidebar.number_input(
        "Early Withdrawal Penalty (%)",
        value=float(config.get("penalty_pct", 10.0)),
        step=1.0,
        help="Statutory excise tax rate assessed by the IRS on early distributions."
    ) / 100.0

    sidebar_params = {
        "state_choice": state_choice,
        "state_tax_rate": state_tax_rate,
        "state_tax_decimal": state_tax_decimal,
        "state_exempts_ret": state_exempts_ret,
        "local_tax_rate": local_tax_rate,
        "local_tax_decimal": local_tax_decimal,
        "rmd_start_age": rmd_start_age,
        "penalty_age": penalty_age,
        "penalty_pct": penalty_pct,
    }

    return profile_container, config, sidebar_params
