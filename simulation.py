from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import numpy_financial as npf
import pandas as pd
import scipy.optimize as opt

from tax_engine import (
    calc_fed_tax,
    calc_irmaa_surcharge,
    calc_ss_multiplier,
    calc_taxable_ss,
    get_glide_return_custom,
    get_gross_for_net_total,
    get_rmd_divisor,
    get_smile_spending,
    withdraw_from_dual_brokerage_dynamic,
    withdraw_proportional,
)

LEDGER_COLUMNS = [
    "Age",
    "Status",
    "Effective Return(s)",
    "Net Spend Target",
    "Trad Beginning",
    "Trad Additions",
    "Trad Withdrawals",
    "Trad Growth",
    "Trad Ending",
    "Roth Beginning",
    "Roth Additions",
    "Roth Withdrawals",
    "Roth Growth",
    "Roth Ending",
    "Brok Beginning",
    "Brok Additions",
    "Brok Withdrawals",
    "Brok Growth",
    "Brok Ending",
    "SS Received",
    "Total Beginning",
    "Total Additions",
    "Total Withdrawals",
    "Total Growth",
    "Total Ending",
    "RMD Amount",
    "Fed Ordinary Tax",
    "Fed Cap Gains Tax",
    "State Tax",
    "IRMAA Surcharge",
    "10% Penalty",
    "P1 Trad 401(k)",
    "P1 Trad IRA",
    "P1 Roth 401(k)",
    "P1 Roth IRA",
    "P1 Brokerage",
    "P2 Trad 401(k)",
    "P2 Trad IRA",
    "P2 Roth 401(k)",
    "P2 Roth IRA",
    "P2 Brokerage"
]


def run_simulation(
    params: Dict[str, Any],
    test_gross_income: float,
    return_data: bool = False,
    allow_negative_brokerage: bool = False,
    mc_mode: bool = False,
    mc_vols: Optional[Dict[str, float]] = None
) -> Union[float, List[float], Dict[str, Any]]:
    is_single = params["is_single"]
    use_smile_model = params["use_smile_model"]
    use_cpi = params["use_cpi"]
    cpi_rate = params["cpi_rate"]
    use_irmaa = params["use_irmaa"]

    p1_salary = params["p1_salary"]
    p1_annual_raise = params["p1_annual_raise"]
    p2_salary = params["p2_salary"]
    p2_annual_raise = params["p2_annual_raise"]

    current_age = params["current_age"]
    retire_age = params["retire_age"]
    target_lifespan = params["target_lifespan"]
    rmd_start_age = params["rmd_start_age"]
    penalty_age = params["penalty_age"]
    penalty_pct = params["penalty_pct"]

    state_tax_decimal = params["state_tax_decimal"]
    state_exempts_ret = params["state_exempts_ret"]

    use_ss = params["use_ss"]
    ss_multiplier_base = params["ss_multiplier_base"]
    p1_fra_benefit = params["p1_fra_benefit"]
    p1_ss_age = params["p1_ss_age"]
    p2_fra_benefit = params["p2_fra_benefit"]
    p2_ss_age = params["p2_ss_age"]

    asset_strategy = params["asset_strategy"]
    pre_ret_trad = params["pre_ret_trad"]
    post_ret_trad = params["post_ret_trad"]
    trad_glide_profile = params["trad_glide_profile"]
    pre_ret_roth = params["pre_ret_roth"]
    post_ret_roth = params["post_ret_roth"]
    roth_glide_profile = params["roth_glide_profile"]
    pre_ret_brok = params["pre_ret_brok"]
    post_ret_brok = params["post_ret_brok"]
    brok_glide_profile = params["brok_glide_profile"]

    p1_trad_401k_start = params["p1_trad_401k_start"]
    p1_trad_401k_cont = params["p1_trad_401k_cont"]
    p1_trad_401k_match = params["p1_trad_401k_match"]
    p1_trad_401k_flat = params["p1_trad_401k_flat"]
    p1_trad_ira_start = params["p1_trad_ira_start"]
    p1_trad_ira_mo = params["p1_trad_ira_mo"]

    p2_trad_401k_start = params["p2_trad_401k_start"]
    p2_trad_401k_cont = params["p2_trad_401k_cont"]
    p2_trad_401k_match = params["p2_trad_401k_match"]
    p2_trad_401k_flat = params["p2_trad_401k_flat"]
    p2_trad_ira_start = params["p2_trad_ira_start"]
    p2_trad_ira_mo = params["p2_trad_ira_mo"]

    p1_roth_401k_start = params["p1_roth_401k_start"]
    p1_roth_401k_cont = params["p1_roth_401k_cont"]
    p1_roth_401k_match = params["p1_roth_401k_match"]
    p1_rollover_roth_at_retire = params["p1_rollover_roth_at_retire"]
    p1_roth_ira_start = params["p1_roth_ira_start"]
    p1_roth_ira_mo = params["p1_roth_ira_mo"]

    p2_roth_401k_start = params["p2_roth_401k_start"]
    p2_roth_401k_cont = params["p2_roth_401k_cont"]
    p2_roth_401k_match = params["p2_roth_401k_match"]
    p2_rollover_roth_at_retire = params["p2_rollover_roth_at_retire"]
    p2_roth_ira_start = params["p2_roth_ira_start"]
    p2_roth_ira_mo = params["p2_roth_ira_mo"]

    p1_brok_start = params["p1_brok_start"]
    p1_brok_mo = params["p1_brok_mo"]
    p2_brok_start = params["p2_brok_start"]
    p2_brok_mo = params["p2_brok_mo"]

    sim_data = []

    p1_trad_401k_bal = p1_trad_401k_start
    p1_trad_ira_bal = p1_trad_ira_start
    p2_trad_401k_bal = p2_trad_401k_start if not is_single else 0.0
    p2_trad_ira_bal = p2_trad_ira_start if not is_single else 0.0

    p1_roth_401k_bal = p1_roth_401k_start
    p1_roth_ira_bal = p1_roth_ira_start
    p2_roth_401k_bal = p2_roth_401k_start if not is_single else 0.0
    p2_roth_ira_bal = p2_roth_ira_start if not is_single else 0.0

    p1_brok_bal = p1_brok_start
    p1_brok_basis = p1_brok_start
    p2_brok_bal = p2_brok_start if not is_single else 0.0
    p2_brok_basis = p2_brok_start if not is_single else 0.0

    curr_p1_sal = p1_salary
    curr_p2_sal = p2_salary if not is_single else 0.0

    total_penalties = 0.0
    total_roth_conv_net = 0.0
    total_rmd_overflow_net = 0.0
    total_tax_living = 0.0
    total_tax_roth = 0.0
    total_tax_rmd = 0.0
    total_tax_brokerage = 0.0
    port_at_retire = 0.0
    total_state_tax_retired = 0.0
    total_irmaa_paid = 0.0
    total_ss_received = 0.0
    ret_balances_dict = {}
    mc_balance_history = []
    dep_age = "Never"
    ending_bal = 0.0

    max_sim_age = max(151, target_lifespan + 1)

    inf_mult_yr0 = 1.0
    base_net_spend = test_gross_income - calc_fed_tax(test_gross_income, inf_mult_yr0, is_single)
    if not state_exempts_ret:
        base_net_spend -= (test_gross_income * state_tax_decimal)
    for age in range(current_age, max_sim_age):
        is_retired = age >= retire_age
        is_penalized = retire_age <= age < penalty_age

        inf_mult = (1.0 + cpi_rate) ** (age - current_age) if use_cpi else 1.0

        trad_bal_tot_start = (p1_trad_401k_bal + p1_trad_ira_bal) + (p2_trad_401k_bal + p2_trad_ira_bal)
        roth_bal_tot_start = (p1_roth_401k_bal + p1_roth_ira_bal) + (p2_roth_401k_bal + p2_roth_ira_bal)
        brok_bal_tot_start = p1_brok_bal + p2_brok_bal
        start_year_total_bal = trad_bal_tot_start + roth_bal_tot_start + brok_bal_tot_start

        if mc_mode:
            mc_balance_history.append(start_year_total_bal)

        if return_data and dep_age == "Never" and start_year_total_bal < 1:
            dep_age = str(age)

        if age == retire_age or (age == current_age and current_age >= retire_age):
            # Execute Roth 401(k) to Roth IRA rollovers at retirement age
            if p1_rollover_roth_at_retire and p1_roth_401k_bal > 0:
                p1_roth_ira_bal += p1_roth_401k_bal
                p1_roth_401k_bal = 0.0
            if not is_single and p2_rollover_roth_at_retire and p2_roth_401k_bal > 0:
                p2_roth_ira_bal += p2_roth_401k_bal
                p2_roth_401k_bal = 0.0

            port_at_retire = start_year_total_bal
            ret_balances_dict = {
                "Trad Ending": trad_bal_tot_start,
                "Roth Ending": roth_bal_tot_start,
                "Brok Ending": brok_bal_tot_start
            }

        b_trad_ret = get_glide_return_custom(age, retire_age, pre_ret_trad, post_ret_trad, trad_glide_profile)
        b_roth_ret = get_glide_return_custom(age, retire_age, pre_ret_roth, post_ret_roth, roth_glide_profile)
        b_brok_ret = get_glide_return_custom(age, retire_age, pre_ret_brok, post_ret_brok, brok_glide_profile)

        if mc_mode and mc_vols:
            vol = mc_vols['pre'] if not is_retired else mc_vols['post']
            ret_trad = float(np.random.normal(b_trad_ret, vol))
            ret_roth = float(np.random.normal(b_roth_ret, vol))
            ret_brok = float(np.random.normal(b_brok_ret, vol))
        else:
            ret_trad = b_trad_ret
            ret_roth = b_roth_ret
            ret_brok = b_brok_ret

        if use_cpi:
            ret_trad = ((1.0 + ret_trad) * (1.0 + cpi_rate)) - 1.0
            ret_roth = ((1.0 + ret_roth) * (1.0 + cpi_rate)) - 1.0
            ret_brok = ((1.0 + ret_brok) * (1.0 + cpi_rate)) - 1.0

        current_spend = get_smile_spending(age, base_net_spend) if use_smile_model and is_retired else (
            base_net_spend if is_retired else 0.0
        )

        if use_cpi and is_retired:
            current_spend *= inf_mult

        fed_tax_paid_yr = 0.0
        state_tax_paid_yr = 0.0
        cg_tax_paid_yr = 0.0
        penalty_paid_yr = 0.0
        rmd_amt_yr = 0.0
        pre_tax_in_yr = 0.0
        pre_tax_out_yr = 0.0
        roth_in_yr = 0.0
        roth_out_yr = 0.0
        brok_in_yr = 0.0
        brok_out_yr = 0.0
        irmaa_yr = 0.0
        ss_yr = 0.0
        growth_p1_trad = 0.0
        growth_p2_trad = 0.0
        growth_p1_roth = 0.0
        growth_p2_roth = 0.0
        growth_p1_brok = 0.0
        growth_p2_brok = 0.0

        if not is_retired:
            p1_trad_401k_in = (
                (curr_p1_sal * p1_trad_401k_cont) +
                (curr_p1_sal * p1_trad_401k_match) +
                p1_trad_401k_flat
            )
            p1_trad_ira_in = p1_trad_ira_mo * 12.0

            p2_trad_401k_in = (
                (curr_p2_sal * p2_trad_401k_cont) +
                (curr_p2_sal * p2_trad_401k_match) +
                p2_trad_401k_flat
            ) if not is_single else 0.0
            p2_trad_ira_in = (p2_trad_ira_mo * 12.0) if not is_single else 0.0

            growth_p1_trad = (p1_trad_401k_bal + p1_trad_401k_in + p1_trad_ira_bal + p1_trad_ira_in) * ret_trad
            growth_p2_trad = (
                p2_trad_401k_bal + p2_trad_401k_in + p2_trad_ira_bal + p2_trad_ira_in
            ) * ret_trad if not is_single else 0.0

            p1_trad_401k_bal = (p1_trad_401k_bal + p1_trad_401k_in) * (1.0 + ret_trad)
            p1_trad_ira_bal = (p1_trad_ira_bal + p1_trad_ira_in) * (1.0 + ret_trad)
            if not is_single:
                p2_trad_401k_bal = (p2_trad_401k_bal + p2_trad_401k_in) * (1.0 + ret_trad)
                p2_trad_ira_bal = (p2_trad_ira_bal + p2_trad_ira_in) * (1.0 + ret_trad)

            p1_roth_401k_in = (
                (curr_p1_sal * p1_roth_401k_cont) +
                (curr_p1_sal * p1_roth_401k_match)
            )
            p1_roth_ira_in = p1_roth_ira_mo * 12.0

            p2_roth_401k_in = (
                (curr_p2_sal * p2_roth_401k_cont) +
                (curr_p2_sal * p2_roth_401k_match)
            ) if not is_single else 0.0
            p2_roth_ira_in = (p2_roth_ira_mo * 12.0) if not is_single else 0.0

            growth_p1_roth = (p1_roth_401k_bal + p1_roth_401k_in + p1_roth_ira_bal + p1_roth_ira_in) * ret_roth
            growth_p2_roth = (
                p2_roth_401k_bal + p2_roth_401k_in + p2_roth_ira_bal + p2_roth_ira_in
            ) * ret_roth if not is_single else 0.0

            p1_roth_401k_bal = (p1_roth_401k_bal + p1_roth_401k_in) * (1.0 + ret_roth)
            p1_roth_ira_bal = (p1_roth_ira_bal + p1_roth_ira_in) * (1.0 + ret_roth)
            if not is_single:
                p2_roth_401k_bal = (p2_roth_401k_bal + p2_roth_401k_in) * (1.0 + ret_roth)
                p2_roth_ira_bal = (p2_roth_ira_bal + p2_roth_ira_in) * (1.0 + ret_roth)

            p1_brok_in = p1_brok_mo * 12.0
            p2_brok_in = p2_brok_mo * 12.0 if not is_single else 0.0

            growth_p1_brok = (p1_brok_bal + p1_brok_in) * ret_brok
            growth_p2_brok = (p2_brok_bal + p2_brok_in) * ret_brok if not is_single else 0.0

            p1_brok_bal = (p1_brok_bal + p1_brok_in) * (1.0 + ret_brok)
            p1_brok_basis += p1_brok_in

            if not is_single:
                p2_brok_bal = (p2_brok_bal + p2_brok_in) * (1.0 + ret_brok)
                p2_brok_basis += p2_brok_in

            pre_tax_in_yr = p1_trad_401k_in + p1_trad_ira_in + p2_trad_401k_in + p2_trad_ira_in
            roth_in_yr = p1_roth_401k_in + p1_roth_ira_in + p2_roth_401k_in + p2_roth_ira_in
            brok_in_yr = p1_brok_in + p2_brok_in

            curr_p1_sal *= (1.0 + p1_annual_raise)
            if not is_single:
                curr_p2_sal *= (1.0 + p2_annual_raise)

            status_label = "Working"

        elif is_penalized:
            if use_ss and age >= p1_ss_age:
                ss_yr += (p1_fra_benefit * 12.0) * calc_ss_multiplier(p1_ss_age) * ss_multiplier_base

            if use_ss and not is_single and age >= p2_ss_age:
                ss_yr += (p2_fra_benefit * 12.0) * calc_ss_multiplier(p2_ss_age) * ss_multiplier_base

            if use_cpi:
                ss_yr *= inf_mult

            total_ss_received += ss_yr

            taxable_ss_base = calc_taxable_ss(ss_yr, 0.0, is_single)
            base_tax_fed = calc_fed_tax(taxable_ss_base, inf_mult, is_single)
            net_ss = ss_yr - base_tax_fed
            fed_tax_paid_yr += base_tax_fed

            ordinary_gross = 0.0
            gains_realized = 0.0

            if net_ss >= current_spend:
                surplus = net_ss - current_spend
                brok_in_yr += surplus

                if is_single:
                    p1_brok_bal += surplus
                    p1_brok_basis += surplus
                else:
                    brok_tot = p1_brok_bal + p2_brok_bal
                    p1_ratio = p1_brok_bal / brok_tot if brok_tot > 0 else 0.5
                    p1_brok_bal += surplus * p1_ratio
                    p1_brok_basis += surplus * p1_ratio
                    p2_brok_bal += surplus * (1.0 - p1_ratio)
                    p2_brok_basis += surplus * (1.0 - p1_ratio)

                total_tax_living += base_tax_fed

            else:
                total_tax_living += base_tax_fed
                shortfall = current_spend - net_ss

                take_roth = min(roth_bal_tot_start, shortfall)
                p1_roth_tot = p1_roth_401k_bal + p1_roth_ira_bal
                p2_roth_tot = p2_roth_401k_bal + p2_roth_ira_bal
                r1, r2 = withdraw_proportional(take_roth, p1_roth_tot, p2_roth_tot)
                r1_401k, r1_ira = withdraw_proportional(r1, p1_roth_401k_bal, p1_roth_ira_bal)
                p1_roth_401k_bal -= r1_401k
                p1_roth_ira_bal -= r1_ira
                if not is_single:
                    r2_401k, r2_ira = withdraw_proportional(r2, p2_roth_401k_bal, p2_roth_ira_bal)
                    p2_roth_401k_bal -= r2_401k
                    p2_roth_ira_bal -= r2_ira
                shortfall -= take_roth
                roth_out_yr = take_roth

                if shortfall > 0:
                    (
                        net_brok_drawn,
                        brok_tax_fed,
                        brok_tax_state,
                        marginal_ord_tax,
                        gains_realized,
                        p1_brok_bal,
                        p1_brok_basis,
                        p2_brok_bal,
                        p2_brok_basis
                    ) = withdraw_from_dual_brokerage_dynamic(
                        shortfall,
                        p1_brok_bal,
                        p1_brok_basis,
                        p2_brok_bal,
                        p2_brok_basis,
                        ordinary_gross,
                        ss_yr,
                        state_tax_decimal,
                        inf_mult,
                        is_single,
                        allow_negative_brokerage
                    )

                    shortfall -= net_brok_drawn
                    brok_out_yr = net_brok_drawn + brok_tax_fed + brok_tax_state + marginal_ord_tax
                    cg_tax_paid_yr += brok_tax_fed
                    fed_tax_paid_yr += marginal_ord_tax
                    state_tax_paid_yr += brok_tax_state
                    total_tax_brokerage += brok_tax_fed
                    total_state_tax_retired += brok_tax_state

                if shortfall > 0 and trad_bal_tot_start > 0:
                    def yield_trad(g: float) -> float:
                        new_taxable_ss = calc_taxable_ss(ss_yr, ordinary_gross + g + gains_realized, is_single)
                        new_ord_tax = calc_fed_tax(ordinary_gross + g + new_taxable_ss, inf_mult, is_single)
                        base_ord_tax_existing = calc_fed_tax(
                            ordinary_gross + calc_taxable_ss(
                                ss_yr,
                                ordinary_gross + gains_realized,
                                is_single
                            ),
                            inf_mult,
                            is_single
                        )
                        marginal_ord = new_ord_tax - base_ord_tax_existing
                        penalty = g * penalty_pct
                        state_tax = 0.0 if state_exempts_ret else (g * state_tax_decimal)
                        return g - marginal_ord - penalty - state_tax

                    try:
                        if yield_trad(trad_bal_tot_start) >= shortfall:
                            res = opt.root_scalar(
                                lambda g: yield_trad(g) - shortfall,
                                bracket=[0.0, trad_bal_tot_start]
                            )
                            take_trad = float(res.root)
                        else:
                            take_trad = trad_bal_tot_start
                    except ValueError:
                        take_trad = min(trad_bal_tot_start, shortfall * 1.5)

                    t1, t2 = withdraw_proportional(
                        take_trad,
                        p1_trad_401k_bal + p1_trad_ira_bal,
                        p2_trad_401k_bal + p2_trad_ira_bal
                    )
                    t1_401k, t1_ira = withdraw_proportional(t1, p1_trad_401k_bal, p1_trad_ira_bal)
                    p1_trad_401k_bal -= t1_401k
                    p1_trad_ira_bal -= t1_ira
                    if not is_single:
                        t2_401k, t2_ira = withdraw_proportional(t2, p2_trad_401k_bal, p2_trad_ira_bal)
                        p2_trad_401k_bal -= t2_401k
                        p2_trad_ira_bal -= t2_ira

                    new_taxable_ss = calc_taxable_ss(
                        ss_yr,
                        ordinary_gross + take_trad + gains_realized,
                        is_single
                    )
                    new_ord_tax = calc_fed_tax(
                        ordinary_gross + take_trad + new_taxable_ss,
                        inf_mult,
                        is_single
                    )
                    base_ord_tax_existing = calc_fed_tax(
                        ordinary_gross + calc_taxable_ss(
                            ss_yr,
                            ordinary_gross + gains_realized,
                            is_single
                        ),
                        inf_mult,
                        is_single
                    )
                    marginal_ord_final = new_ord_tax - base_ord_tax_existing
                    trad_tax_state = 0.0 if state_exempts_ret else (take_trad * state_tax_decimal)

                    pre_tax_out_yr = take_trad
                    fed_tax_paid_yr += marginal_ord_final
                    state_tax_paid_yr += trad_tax_state
                    penalty_paid_yr = take_trad * penalty_pct
                    total_penalties += penalty_paid_yr
                    total_tax_living += marginal_ord_final
                    total_state_tax_retired += trad_tax_state

            if use_irmaa and age >= 65:
                magi = (
                    ordinary_gross +
                    pre_tax_out_yr +
                    gains_realized +
                    calc_taxable_ss(
                        ss_yr,
                        ordinary_gross + pre_tax_out_yr + gains_realized,
                        is_single
                    )
                )

                irmaa_bill = calc_irmaa_surcharge(magi, inf_mult, is_single)

                if irmaa_bill > 0:
                    irmaa_yr = irmaa_bill
                    total_irmaa_paid += irmaa_bill

                    pull_roth = min(roth_bal_tot_start, irmaa_bill)
                    r1, r2 = withdraw_proportional(
                        pull_roth,
                        p1_roth_401k_bal + p1_roth_ira_bal,
                        p2_roth_401k_bal + p2_roth_ira_bal
                    )
                    r1_401k, r1_ira = withdraw_proportional(r1, p1_roth_401k_bal, p1_roth_ira_bal)
                    p1_roth_401k_bal -= r1_401k
                    p1_roth_ira_bal -= r1_ira
                    if not is_single:
                        r2_401k, r2_ira = withdraw_proportional(r2, p2_roth_401k_bal, p2_roth_ira_bal)
                        p2_roth_401k_bal -= r2_401k
                        p2_roth_ira_bal -= r2_ira
                    roth_out_yr += pull_roth

                    rem_irmaa = irmaa_bill - pull_roth

                    if rem_irmaa > 0:
                        (
                            _,
                            irmaa_cg_fed,
                            irmaa_cg_state,
                            marginal_ord_tax,
                            gains_realized_irmaa,
                            p1_brok_bal,
                            p1_brok_basis,
                            p2_brok_bal,
                            p2_brok_basis
                        ) = withdraw_from_dual_brokerage_dynamic(
                            rem_irmaa,
                            p1_brok_bal,
                            p1_brok_basis,
                            p2_brok_bal,
                            p2_brok_basis,
                            ordinary_gross + pre_tax_out_yr + gains_realized,
                            ss_yr,
                            state_tax_decimal,
                            inf_mult,
                            is_single,
                            allow_negative_brokerage
                        )

                        brok_out_yr += rem_irmaa + irmaa_cg_fed + irmaa_cg_state + marginal_ord_tax
                        cg_tax_paid_yr += irmaa_cg_fed
                        fed_tax_paid_yr += marginal_ord_tax
                        state_tax_paid_yr += irmaa_cg_state
                        total_tax_brokerage += irmaa_cg_fed
                        total_state_tax_retired += irmaa_cg_state

            growth_p1_trad = (p1_trad_401k_bal + p1_trad_ira_bal) * ret_trad
            growth_p2_trad = (p2_trad_401k_bal + p2_trad_ira_bal) * ret_trad if not is_single else 0.0
            growth_p1_roth = (p1_roth_401k_bal + p1_roth_ira_bal) * ret_roth
            growth_p2_roth = (p2_roth_401k_bal + p2_roth_ira_bal) * ret_roth if not is_single else 0.0
            growth_p1_brok = p1_brok_bal * ret_brok
            growth_p2_brok = p2_brok_bal * ret_brok if not is_single else 0.0

            p1_trad_401k_bal *= (1.0 + ret_trad)
            p1_trad_ira_bal *= (1.0 + ret_trad)
            if not is_single:
                p2_trad_401k_bal *= (1.0 + ret_trad)
                p2_trad_ira_bal *= (1.0 + ret_trad)

            p1_roth_401k_bal *= (1.0 + ret_roth)
            p1_roth_ira_bal *= (1.0 + ret_roth)
            if not is_single:
                p2_roth_401k_bal *= (1.0 + ret_roth)
                p2_roth_ira_bal *= (1.0 + ret_roth)

            p1_brok_bal *= (1.0 + ret_brok)
            if not is_single:
                p2_brok_bal *= (1.0 + ret_brok)

            status_label = "Phase 1 (Penalty)"

        else:
            if use_ss and age >= p1_ss_age:
                ss_yr += (p1_fra_benefit * 12.0) * calc_ss_multiplier(p1_ss_age) * ss_multiplier_base

            if use_ss and not is_single and age >= p2_ss_age:
                ss_yr += (p2_fra_benefit * 12.0) * calc_ss_multiplier(p2_ss_age) * ss_multiplier_base

            if use_cpi:
                ss_yr *= inf_mult

            total_ss_received += ss_yr

            years_remaining = max(1, target_lifespan - age + 1)
            if age > target_lifespan:
                years_remaining = max(1, 120 - age + 1)

            pmt = (
                -npf.pmt(
                    b_trad_ret,
                    years_remaining,
                    trad_bal_tot_start / inf_mult
                ) * inf_mult
            ) if trad_bal_tot_start > 0 else 0.0

            rmd = 0.0
            if age >= rmd_start_age and trad_bal_tot_start > 0:
                rmd = trad_bal_tot_start / get_rmd_divisor(age)
                rmd_amt_yr = rmd

            gross_need = get_gross_for_net_total(
                current_spend,
                ss_yr,
                state_tax_decimal,
                state_exempts_ret,
                is_single,
                inf_mult,
                False,
                0.0
            )

            gross_trad = min(trad_bal_tot_start, max(rmd, float(pmt), gross_need))
            pre_tax_out_yr = gross_trad
            ordinary_gross = gross_trad

            taxable_ss = calc_taxable_ss(ss_yr, gross_trad, is_single)
            trad_tax_fed = calc_fed_tax(gross_trad + taxable_ss, inf_mult, is_single)
            trad_tax_state = 0.0 if state_exempts_ret else (gross_trad * state_tax_decimal)

            net_trad_and_ss = gross_trad + ss_yr - trad_tax_fed - trad_tax_state
            fed_tax_paid_yr += trad_tax_fed
            state_tax_paid_yr += trad_tax_state

            t1, t2 = withdraw_proportional(
                gross_trad,
                p1_trad_401k_bal + p1_trad_ira_bal,
                p2_trad_401k_bal + p2_trad_ira_bal
            )
            t1_401k, t1_ira = withdraw_proportional(t1, p1_trad_401k_bal, p1_trad_ira_bal)
            p1_trad_401k_bal -= t1_401k
            p1_trad_ira_bal -= t1_ira
            if not is_single:
                t2_401k, t2_ira = withdraw_proportional(t2, p2_trad_401k_bal, p2_trad_ira_bal)
                p2_trad_401k_bal -= t2_401k
                p2_trad_ira_bal -= t2_ira

            gains_realized = 0.0

            if net_trad_and_ss >= current_spend:
                surplus = net_trad_and_ss - current_spend
                ratio_living = current_spend / net_trad_and_ss if net_trad_and_ss > 0 else 0.0
                ratio_surplus = surplus / net_trad_and_ss if net_trad_and_ss > 0 else 0.0

                total_tax_living += trad_tax_fed * ratio_living
                total_state_tax_retired += trad_tax_state

                taxable_ss_no_trad = calc_taxable_ss(ss_yr, 0.0, is_single)
                fed_tax_no_trad = calc_fed_tax(taxable_ss_no_trad, inf_mult, is_single)
                net_ss_only = ss_yr - fed_tax_no_trad
                net_trad_yield = net_trad_and_ss - net_ss_only

                if age < rmd_start_age:
                    roth_in_yr = max(0.0, min(surplus, net_trad_yield))
                    brok_in_yr = surplus - roth_in_yr

                    if is_single:
                        p1_roth_ira_bal += roth_in_yr
                    else:
                        p1_roth_ira_bal += roth_in_yr / 2.0
                        p2_roth_ira_bal += roth_in_yr / 2.0

                    total_roth_conv_net += roth_in_yr

                    total_tax_roth += (
                        trad_tax_fed * (roth_in_yr / net_trad_and_ss)
                    ) if net_trad_and_ss > 0 else 0.0

                    if brok_in_yr > 0:
                        if is_single:
                            p1_brok_bal += brok_in_yr
                            p1_brok_basis += brok_in_yr
                        else:
                            brok_tot = p1_brok_bal + p2_brok_bal
                            p1_ratio = p1_brok_bal / brok_tot if brok_tot > 0 else 0.5
                            p1_brok_bal += brok_in_yr * p1_ratio
                            p1_brok_basis += brok_in_yr * p1_ratio
                            p2_brok_bal += brok_in_yr * (1.0 - p1_ratio)
                            p2_brok_basis += brok_in_yr * (1.0 - p1_ratio)
                else:
                    if is_single:
                        p1_brok_bal += surplus
                        p1_brok_basis += surplus
                    else:
                        brok_tot = p1_brok_bal + p2_brok_bal
                        p1_ratio = p1_brok_bal / brok_tot if brok_tot > 0 else 0.5
                        p1_brok_bal += surplus * p1_ratio
                        p1_brok_basis += surplus * p1_ratio
                        p2_brok_bal += surplus * (1.0 - p1_ratio)
                        p2_brok_basis += surplus * (1.0 - p1_ratio)

                    brok_in_yr = surplus
                    total_rmd_overflow_net += surplus
                    total_tax_rmd += trad_tax_fed * ratio_surplus

            else:
                total_tax_living += trad_tax_fed
                total_state_tax_retired += trad_tax_state

                shortfall = current_spend - net_trad_and_ss

                take_roth = min(roth_bal_tot_start, shortfall)
                r1, r2 = withdraw_proportional(
                    take_roth,
                    p1_roth_401k_bal + p1_roth_ira_bal,
                    p2_roth_401k_bal + p2_roth_ira_bal
                )
                r1_401k, r1_ira = withdraw_proportional(r1, p1_roth_401k_bal, p1_roth_ira_bal)
                p1_roth_401k_bal -= r1_401k
                p1_roth_ira_bal -= r1_ira
                if not is_single:
                    r2_401k, r2_ira = withdraw_proportional(r2, p2_roth_401k_bal, p2_roth_ira_bal)
                    p2_roth_401k_bal -= r2_401k
                    p2_roth_ira_bal -= r2_ira

                shortfall -= take_roth
                roth_out_yr = take_roth

                if shortfall > 0:
                    (
                        net_brok_drawn,
                        brok_tax_fed,
                        brok_tax_state,
                        marginal_ord_tax,
                        gains_realized,
                        p1_brok_bal,
                        p1_brok_basis,
                        p2_brok_bal,
                        p2_brok_basis
                    ) = withdraw_from_dual_brokerage_dynamic(
                        shortfall,
                        p1_brok_bal,
                        p1_brok_basis,
                        p2_brok_bal,
                        p2_brok_basis,
                        ordinary_gross,
                        ss_yr,
                        state_tax_decimal,
                        inf_mult,
                        is_single,
                        allow_negative_brokerage
                    )

                    shortfall -= net_brok_drawn
                    brok_out_yr = net_brok_drawn + brok_tax_fed + brok_tax_state + marginal_ord_tax
                    cg_tax_paid_yr += brok_tax_fed
                    fed_tax_paid_yr += marginal_ord_tax
                    state_tax_paid_yr += brok_tax_state
                    total_tax_brokerage += brok_tax_fed
                    total_state_tax_retired += brok_tax_state

            if use_irmaa and age >= 65:
                magi = ordinary_gross + gains_realized + calc_taxable_ss(
                    ss_yr,
                    ordinary_gross + gains_realized,
                    is_single
                )

                irmaa_bill = calc_irmaa_surcharge(magi, inf_mult, is_single)

                if irmaa_bill > 0:
                    irmaa_yr = irmaa_bill
                    total_irmaa_paid += irmaa_bill

                    pull_roth = min(roth_bal_tot_start, irmaa_bill)
                    r1, r2 = withdraw_proportional(
                        pull_roth,
                        p1_roth_401k_bal + p1_roth_ira_bal,
                        p2_roth_401k_bal + p2_roth_ira_bal
                    )
                    r1_401k, r1_ira = withdraw_proportional(r1, p1_roth_401k_bal, p1_roth_ira_bal)
                    p1_roth_401k_bal -= r1_401k
                    p1_roth_ira_bal -= r1_ira
                    if not is_single:
                        r2_401k, r2_ira = withdraw_proportional(r2, p2_roth_401k_bal, p2_roth_ira_bal)
                        p2_roth_401k_bal -= r2_401k
                        p2_roth_ira_bal -= r2_ira
                    roth_out_yr += pull_roth

                    rem_irmaa = irmaa_bill - pull_roth

                    if rem_irmaa > 0:
                        (
                            _,
                            irmaa_cg_fed,
                            irmaa_cg_state,
                            marginal_ord_tax,
                            gains_realized_irmaa,
                            p1_brok_bal,
                            p1_brok_basis,
                            p2_brok_bal,
                            p2_brok_basis
                        ) = withdraw_from_dual_brokerage_dynamic(
                            rem_irmaa,
                            p1_brok_bal,
                            p1_brok_basis,
                            p2_brok_bal,
                            p2_brok_basis,
                            ordinary_gross + gains_realized,
                            ss_yr,
                            state_tax_decimal,
                            inf_mult,
                            is_single,
                            allow_negative_brokerage
                        )

                        brok_out_yr += rem_irmaa + irmaa_cg_fed + irmaa_cg_state + marginal_ord_tax
                        cg_tax_paid_yr += irmaa_cg_fed
                        fed_tax_paid_yr += marginal_ord_tax
                        state_tax_paid_yr += irmaa_cg_state
                        total_tax_brokerage += irmaa_cg_fed
                        total_state_tax_retired += irmaa_cg_state

            growth_p1_trad = (p1_trad_401k_bal + p1_trad_ira_bal) * ret_trad
            growth_p2_trad = (p2_trad_401k_bal + p2_trad_ira_bal) * ret_trad if not is_single else 0.0
            growth_p1_roth = (p1_roth_401k_bal + p1_roth_ira_bal) * ret_roth
            growth_p2_roth = (p2_roth_401k_bal + p2_roth_ira_bal) * ret_roth if not is_single else 0.0
            growth_p1_brok = p1_brok_bal * ret_brok
            growth_p2_brok = p2_brok_bal * ret_brok if not is_single else 0.0

            p1_trad_401k_bal *= (1.0 + ret_trad)
            p1_trad_ira_bal *= (1.0 + ret_trad)
            if not is_single:
                p2_trad_401k_bal *= (1.0 + ret_trad)
                p2_trad_ira_bal *= (1.0 + ret_trad)

            p1_roth_401k_bal *= (1.0 + ret_roth)
            p1_roth_ira_bal *= (1.0 + ret_roth)
            if not is_single:
                p2_roth_401k_bal *= (1.0 + ret_roth)
                p2_roth_ira_bal *= (1.0 + ret_roth)

            p1_brok_bal *= (1.0 + ret_brok)
            if not is_single:
                p2_brok_bal *= (1.0 + ret_brok)

            status_label = "Phase 2 (Levelized)" if age < rmd_start_age else "Phase 3 (RMDs)"

        trad_bal_tot_end = (p1_trad_401k_bal + p1_trad_ira_bal) + (p2_trad_401k_bal + p2_trad_ira_bal)
        roth_bal_tot_end = (p1_roth_401k_bal + p1_roth_ira_bal) + (p2_roth_401k_bal + p2_roth_ira_bal)
        brok_bal_tot_end = p1_brok_bal + p2_brok_bal
        end_year_total_bal = trad_bal_tot_end + roth_bal_tot_end + brok_bal_tot_end

        trad_growth_tot = growth_p1_trad + growth_p2_trad
        roth_growth_tot = growth_p1_roth + growth_p2_roth
        brok_growth_tot = growth_p1_brok + growth_p2_brok
        total_growth_yr = trad_growth_tot + roth_growth_tot + brok_growth_tot

        total_in_yr = pre_tax_in_yr + roth_in_yr + brok_in_yr
        total_out_yr = pre_tax_out_yr + roth_out_yr + brok_out_yr

        if return_data and not mc_mode and age <= target_lifespan:
            ret_display = (
                f"{b_trad_ret * 100:.1f}%"
                if asset_strategy == "Unified Portfolio"
                else f"T:{b_trad_ret * 100:.1f}% | R:{b_roth_ret * 100:.1f}% | B:{b_brok_ret * 100:.1f}%"
            )

            sim_data.append([
                age,
                status_label,
                ret_display,
                round(current_spend),
                round(trad_bal_tot_start),
                round(pre_tax_in_yr),
                round(pre_tax_out_yr),
                round(trad_growth_tot),
                round(trad_bal_tot_end),
                round(roth_bal_tot_start),
                round(roth_in_yr),
                round(roth_out_yr),
                round(roth_growth_tot),
                round(roth_bal_tot_end),
                round(brok_bal_tot_start),
                round(brok_in_yr),
                round(brok_out_yr),
                round(brok_growth_tot),
                round(brok_bal_tot_end),
                round(ss_yr),
                round(start_year_total_bal),
                round(total_in_yr),
                round(total_out_yr),
                round(total_growth_yr),
                round(end_year_total_bal),
                round(rmd_amt_yr),
                round(fed_tax_paid_yr),
                round(cg_tax_paid_yr),
                round(state_tax_paid_yr),
                round(irmaa_yr),
                round(penalty_paid_yr),
                round(p1_trad_401k_bal),
                round(p1_trad_ira_bal),
                round(p1_roth_401k_bal),
                round(p1_roth_ira_bal),
                round(p1_brok_bal),
                round(p2_trad_401k_bal),
                round(p2_trad_ira_bal),
                round(p2_roth_401k_bal),
                round(p2_roth_ira_bal),
                round(p2_brok_bal)
            ])

        if age == target_lifespan:
            ending_bal = end_year_total_bal
            if mc_mode:
                return mc_balance_history
            if return_data:
                break

    if dep_age is None:
        dep_age = "Never"

    if return_data:
        return {
            "data": sim_data,
            "ending_bal": ending_bal,
            "portfolio_at_retire": port_at_retire,
            "tot_penalties": total_penalties,
            "tot_roth_conv_net": total_roth_conv_net,
            "tot_rmd_overflow_net": total_rmd_overflow_net,
            "tot_tax_living": total_tax_living,
            "tot_tax_roth": total_tax_roth,
            "tot_tax_rmd": total_tax_rmd,
            "tot_tax_brokerage": total_tax_brokerage,
            "tot_state_tax_retired": total_state_tax_retired,
            "tot_irmaa_paid": total_irmaa_paid,
            "tot_ss_received": total_ss_received,
            "depletion_age": dep_age,
            "retire_balances_dict": ret_balances_dict
        }

    return float(ending_bal)


def build_results_dataframe(sim_data: List[List[Any]]) -> pd.DataFrame:
    return pd.DataFrame(sim_data, columns=LEDGER_COLUMNS)


def solve_max_spend_zero(params: Dict[str, Any]) -> float:
    try:
        res_zero = opt.root_scalar(
            lambda x: float(run_simulation(params, x, allow_negative_brokerage=True)),
            bracket=[0, 3000000],
            method="brentq"
        )
        return float(res_zero.root)
    except ValueError:
        return 0.0


def solve_max_spend_stable(params: Dict[str, Any], portfolio_at_retire_val: float) -> float:
    try:
        res_stable = opt.root_scalar(
            lambda x: float(run_simulation(params, x, allow_negative_brokerage=True)) - portfolio_at_retire_val,
            bracket=[0, 3000000],
            method="brentq"
        )
        return float(res_stable.root)
    except ValueError:
        return 0.0


def run_monte_carlo(
    params: Dict[str, Any],
    test_gross_income: float,
    n_simulations: int,
    vol_pre: float,
    vol_post: float
) -> Tuple[List[List[float]], int]:
    all_balances: List[List[float]] = []
    successes = 0
    mc_vols = {"pre": vol_pre, "post": vol_post}

    for _ in range(n_simulations):
        bal_history = run_simulation(
            params,
            test_gross_income,
            return_data=True,
            mc_mode=True,
            mc_vols=mc_vols
        )
        if isinstance(bal_history, list):
            all_balances.append(bal_history)
            if len(bal_history) > 0 and bal_history[-1] > 0:
                successes += 1

    return all_balances, successes
