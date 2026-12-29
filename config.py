import copy
import json
import os
from typing import Any, Dict, List, Optional, Tuple

# ==========================================
# CONSTANTS & DEFAULT CONFIGURATION
# ==========================================
US_STATES = [
    "Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware",
    "Florida", "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky",
    "Louisiana", "Maine", "Maryland", "Massachusetts", "Michigan", "Minnesota", "Mississippi",
    "Missouri", "Montana", "Nebraska", "Nevada", "New Hampshire", "New Jersey", "New Mexico",
    "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma", "Oregon", "Pennsylvania",
    "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah", "Vermont",
    "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming"
]

ZERO_TAX_STATES = [
    "Alaska", "Florida", "Nevada", "New Hampshire", "South Dakota", "Tennessee", "Texas", "Washington",
    "Wyoming"
]

RET_EXEMPT_STATES = ["Pennsylvania", "Illinois", "Mississippi", "Iowa"]

GLIDE_OPTIONS = [
    "Safe (Standard TDF)",
    "Moderate (Taxable Bridge)",
    "Delayed (Roth Heritage)",
    "No Glide (Abrupt Drop)"
]

DEFAULT_CONFIG: Dict[str, Any] = {
    "num_people": "2 People",
    "state": "Pennsylvania",
    "state_tax_rate": 3.07,
    "state_exempts_ret": True,
    "local_tax_rate": 1.0,
    "current_age": 35,
    "retire_age": 65,
    "target_lifespan": 95,
    "asset_strategy": "Unified Portfolio",
    "pre_ret_return": 7.0,
    "post_ret_return": 4.0,
    "unified_glide_profile": "Safe (Standard TDF)",
    "pre_ret_trad": 6.0,
    "post_ret_trad": 3.5,
    "trad_glide_profile": "Safe (Standard TDF)",
    "pre_ret_roth": 8.5,
    "post_ret_roth": 6.0,
    "roth_glide_profile": "Delayed (Roth Heritage)",
    "pre_ret_brok": 7.5,
    "post_ret_brok": 5.0,
    "brok_glide_profile": "Moderate (Taxable Bridge)",
    "target_gross_income": 100000,
    "use_ss": True,
    "ss_payout_scenario": "100% (Scheduled Benefits)",
    "p1_fra_benefit": 2500,
    "p1_ss_age": 67,
    "p2_fra_benefit": 2000,
    "p2_ss_age": 67,
    "rmd_start_age": 75,
    "penalty_age": 60,
    "penalty_pct": 10.0,
    "use_smile_model": True,
    "use_cpi": False,
    "cpi_rate": 2.5,
    "use_irmaa": False,
    "use_aca": False,
    "aca_annual_premium": 16000.0,
    "aca_enforce_cliff": True,
    "show_trad_401k": True,
    "show_trad_ira": True,
    "show_roth_401k": True,
    "show_roth_ira": True,
    "show_brokerage": True,
    "p1_salary": 70000,
    "p1_bonus": 0,
    "p1_annual_raise": 2.5,
    "p1_trad_401k_start": 45000,
    "p1_trad_401k_cont": 6.0,
    "p1_trad_401k_match": 4.0,
    "p1_trad_401k_flat": 0,
    "p1_trad_ira_start": 0,
    "p1_trad_ira_mo": 0,
    "p1_roth_401k_start": 0,
    "p1_roth_401k_start_basis": 0,
    "p1_roth_401k_cont": 0.0,
    "p1_roth_401k_match": 0.0,
    "p1_roth_ira_start": 5000,
    "p1_roth_ira_start_basis": 5000,
    "p1_roth_ira_mo": 100,
    "p1_brok_start": 2000,
    "p1_brok_start_basis": 2000,
    "p1_brok_mo": 0,
    "p2_salary": 65000,
    "p2_bonus": 0,
    "p2_annual_raise": 2.5,
    "p2_trad_401k_start": 35000,
    "p2_trad_401k_cont": 6.0,
    "p2_trad_401k_match": 4.0,
    "p2_trad_401k_flat": 0,
    "p2_trad_ira_start": 0,
    "p2_trad_ira_mo": 0,
    "p2_roth_401k_start": 0,
    "p2_roth_401k_start_basis": 0,
    "p2_roth_401k_cont": 0.0,
    "p2_roth_401k_match": 0.0,
    "p2_roth_ira_start": 5000,
    "p2_roth_ira_start_basis": 5000,
    "p2_roth_ira_mo": 100,
    "p2_brok_start": 2000,
    "p2_brok_start_basis": 2000,
    "p2_brok_mo": 0
}


def get_default_config() -> Dict[str, Any]:
    return copy.deepcopy(DEFAULT_CONFIG)


def normalize_profile_config(custom_config: Dict[str, Any]) -> Dict[str, Any]:
    normalized = dict(custom_config)
    if "target_net_income" in normalized and "target_gross_income" not in normalized:
        normalized["target_gross_income"] = normalized["target_net_income"]
    for start_key, basis_key in [
        ("p1_brok_start", "p1_brok_start_basis"),
        ("p2_brok_start", "p2_brok_start_basis"),
        ("p1_roth_ira_start", "p1_roth_ira_start_basis"),
        ("p2_roth_ira_start", "p2_roth_ira_start_basis"),
        ("p1_roth_401k_start", "p1_roth_401k_start_basis"),
        ("p2_roth_401k_start", "p2_roth_401k_start_basis"),
    ]:
        if start_key in normalized and basis_key not in normalized:
            normalized[basis_key] = normalized[start_key]
    return normalized


def resolve_profile_path(base_dir: str, argv: List[str]) -> Tuple[str, str]:
    profile_filename = "my_profile.json"
    if "--profile" in argv:
        try:
            idx = argv.index("--profile")
            profile_filename = argv[idx + 1]
        except IndexError:
            pass
    profile_path = profile_filename if os.path.isabs(profile_filename) else os.path.join(base_dir, profile_filename)
    return profile_filename, profile_path


def load_local_profile(base_dir: str, argv: List[str], bypass_local: bool = False) -> Tuple[Dict[str, Any], Optional[str]]:
    cfg = get_default_config()
    profile_filename, profile_path = resolve_profile_path(base_dir, argv)
    profile_loaded_name = None

    if not bypass_local and os.path.exists(profile_path):
        with open(profile_path, "r") as f:
            custom_config = normalize_profile_config(json.load(f))
            cfg.update(custom_config)
            profile_loaded_name = profile_filename

    return cfg, profile_loaded_name


def build_export_settings(params: Dict[str, Any]) -> Dict[str, Any]:
    is_single = params["is_single"]
    use_ss = params["use_ss"]
    use_cpi = params["use_cpi"]

    return {
        "num_people": params["num_people_choice"],
        "state": params["state_choice"],
        "state_tax_rate": round(params["state_tax_rate"], 2),
        "state_exempts_ret": params["state_exempts_ret"],
        "local_tax_rate": round(params["local_tax_rate"], 2),
        "current_age": params["current_age"],
        "retire_age": params["retire_age"],
        "target_lifespan": params["target_lifespan"],
        "asset_strategy": params["asset_strategy"],
        "pre_ret_return": round(params["pre_ret_return"] * 100, 2),
        "post_ret_return": round(params["post_ret_return"] * 100, 2),
        "unified_glide_profile": params["unified_glide_profile"],
        "pre_ret_trad": round(params["pre_ret_trad"] * 100, 2),
        "post_ret_trad": round(params["post_ret_trad"] * 100, 2),
        "trad_glide_profile": params["trad_glide_profile"],
        "pre_ret_roth": round(params["pre_ret_roth"] * 100, 2),
        "post_ret_roth": round(params["post_ret_roth"] * 100, 2),
        "roth_glide_profile": params["roth_glide_profile"],
        "pre_ret_brok": round(params["pre_ret_brok"] * 100, 2),
        "post_ret_brok": round(params["post_ret_brok"] * 100, 2),
        "brok_glide_profile": params["brok_glide_profile"],
        "rmd_start_age": params["rmd_start_age"],
        "p1_salary": params["p1_salary"],
        "p1_bonus": params["p1_bonus"],
        "p1_annual_raise": round(params["p1_annual_raise"] * 100, 2),
        "use_ss": use_ss,
        "ss_payout_scenario": params["ss_payout_scenario"] if use_ss else "100% (Scheduled Benefits)",
        "p1_fra_benefit": params["p1_fra_benefit"],
        "p1_ss_age": params["p1_ss_age"],
        "show_trad_401k": params["show_trad_401k"],
        "show_trad_ira": params["show_trad_ira"],
        "show_roth_401k": params["show_roth_401k"],
        "show_roth_ira": params["show_roth_ira"],
        "show_brokerage": params["show_brokerage"],
        "p1_trad_401k_start": params["p1_trad_401k_start"],
        "p1_trad_401k_cont": round(params["p1_trad_401k_cont"] * 100, 2),
        "p1_trad_401k_match": round(params["p1_trad_401k_match"] * 100, 2),
        "p1_trad_401k_flat": params["p1_trad_401k_flat"],
        "p1_trad_ira_start": params["p1_trad_ira_start"],
        "p1_trad_ira_mo": params["p1_trad_ira_mo"],
        "p1_roth_401k_start": params["p1_roth_401k_start"],
        "p1_roth_401k_start_basis": params["p1_roth_401k_start_basis"],
        "p1_roth_401k_cont": round(params["p1_roth_401k_cont"] * 100, 2),
        "p1_roth_401k_match": round(params["p1_roth_401k_match"] * 100, 2),
        "p1_rollover_roth_at_retire": params["p1_rollover_roth_at_retire"],
        "p1_roth_ira_start": params["p1_roth_ira_start"],
        "p1_roth_ira_start_basis": params["p1_roth_ira_start_basis"],
        "p1_roth_ira_mo": params["p1_roth_ira_mo"],
        "p1_brok_start": params["p1_brok_start"],
        "p1_brok_start_basis": params["p1_brok_start_basis"],
        "p1_brok_mo": params["p1_brok_mo"],
        "p2_salary": params["p2_salary"] if not is_single else 0.0,
        "p2_bonus": params["p2_bonus"] if not is_single else 0.0,
        "p2_annual_raise": round(params["p2_annual_raise"] * 100, 2) if not is_single else 0.0,
        "p2_fra_benefit": params["p2_fra_benefit"] if not is_single else 0.0,
        "p2_ss_age": params["p2_ss_age"] if not is_single else 67,
        "p2_trad_401k_start": params["p2_trad_401k_start"] if not is_single else 0.0,
        "p2_trad_401k_cont": round(params["p2_trad_401k_cont"] * 100, 2) if not is_single else 0.0,
        "p2_trad_401k_match": round(params["p2_trad_401k_match"] * 100, 2) if not is_single else 0.0,
        "p2_trad_401k_flat": params["p2_trad_401k_flat"] if not is_single else 0.0,
        "p2_trad_ira_start": params["p2_trad_ira_start"] if not is_single else 0.0,
        "p2_trad_ira_mo": params["p2_trad_ira_mo"] if not is_single else 0.0,
        "p2_roth_401k_start": params["p2_roth_401k_start"] if not is_single else 0.0,
        "p2_roth_401k_start_basis": params["p2_roth_401k_start_basis"] if not is_single else 0.0,
        "p2_roth_401k_cont": round(params["p2_roth_401k_cont"] * 100, 2) if not is_single else 0.0,
        "p2_roth_401k_match": round(params["p2_roth_401k_match"] * 100, 2) if not is_single else 0.0,
        "p2_rollover_roth_at_retire": params["p2_rollover_roth_at_retire"] if not is_single else False,
        "p2_roth_ira_start": params["p2_roth_ira_start"] if not is_single else 0.0,
        "p2_roth_ira_start_basis": params["p2_roth_ira_start_basis"] if not is_single else 0.0,
        "p2_roth_ira_mo": params["p2_roth_ira_mo"] if not is_single else 0.0,
        "p2_brok_start": params["p2_brok_start"] if not is_single else 0.0,
        "p2_brok_start_basis": params["p2_brok_start_basis"] if not is_single else 0.0,
        "p2_brok_mo": params["p2_brok_mo"] if not is_single else 0.0,
        "target_gross_income": params["target_gross_income"],
        "penalty_age": params["penalty_age"],
        "penalty_pct": round(params["penalty_pct"] * 100, 2),
        "use_smile_model": params["use_smile_model"],
        "use_cpi": use_cpi,
        "cpi_rate": round(params["cpi_rate"] * 100, 2) if use_cpi else 2.5,
        "use_irmaa": params["use_irmaa"],
        "use_aca": params["use_aca"],
        "aca_annual_premium": params["aca_annual_premium"],
        "aca_enforce_cliff": params["aca_enforce_cliff"]
    }


def export_settings_json(params: Dict[str, Any]) -> str:
    return json.dumps(build_export_settings(params), indent=4)
