from functools import lru_cache
from typing import List, Tuple

import scipy.optimize as opt


# ==========================================
# HELPER FUNCTIONS & IRS TAX ENGINE
# ==========================================
def estimate_pia(salary: float) -> float:
    aime = salary / 12.0
    if aime <= 1286.0:
        return aime * 0.90
    elif aime <= 7749.0:
        return (1286.0 * 0.90) + ((aime - 1286.0) * 0.32)
    else:
        return (1286.0 * 0.90) + ((7749.0 - 1286.0) * 0.32) + ((aime - 7749.0) * 0.15)


def calc_ss_multiplier(claim_age: int) -> float:
    fra = 67
    if claim_age == fra:
        return 1.0
    elif claim_age < fra:
        months_early = (fra - claim_age) * 12.0
        red_36 = min(36.0, months_early) * (5.0 / 9.0) / 100.0
        red_more = max(0.0, months_early - 36.0) * (5.0 / 12.0) / 100.0
        return float(1.0 - red_36 - red_more)
    else:
        months_delayed = (claim_age - fra) * 12.0
        return float(1.0 + (months_delayed * (8.0 / 12.0) / 100.0))


def calc_fed_tax(gross: float, inf_mult: float = 1.0, is_single_filer: bool = False) -> float:
    sd = (14600.0 if is_single_filer else 29200.0) * inf_mult
    taxable = max(0.0, gross - sd)
    tax = 0.0

    if is_single_filer:
        brackets = [
            (11600.0 * inf_mult, 0.10),
            (35550.0 * inf_mult, 0.12),
            (53325.0 * inf_mult, 0.22),
            (91425.0 * inf_mult, 0.24),
            (49650.0 * inf_mult, 0.32),
            (362350.0 * inf_mult, 0.35),
            (10000000.0 * inf_mult, 0.37)
        ]
    else:
        brackets = [
            (23200.0 * inf_mult, 0.10),
            (71100.0 * inf_mult, 0.12),
            (106650.0 * inf_mult, 0.22),
            (182850.0 * inf_mult, 0.24),
            (99300.0 * inf_mult, 0.32),
            (246950.0 * inf_mult, 0.35),
            (10000000.0 * inf_mult, 0.37)
        ]

    cur = taxable
    for b_size, rate in brackets:
        chunk = min(cur, b_size)
        tax += chunk * rate
        cur -= chunk
        if cur <= 0:
            break

    return float(tax)


def get_marginal_rate(taxable_gross: float, is_single_filer: bool) -> float:
    sd = 14600.0 if is_single_filer else 29200.0
    taxable = max(0.0, taxable_gross - sd)

    if taxable == 0:
        return 0.0

    if is_single_filer:
        brackets = [
            (11600.0, 0.10),
            (35550.0, 0.12),
            (53325.0, 0.22),
            (91425.0, 0.24),
            (49650.0, 0.32),
            (362350.0, 0.35),
            (10000000.0, 0.37)
        ]
    else:
        brackets = [
            (23200.0, 0.10),
            (71100.0, 0.12),
            (106650.0, 0.22),
            (182850.0, 0.24),
            (99300.0, 0.32),
            (246950.0, 0.35),
            (10000000.0, 0.37)
        ]

    cur = taxable
    for b_size, rate in brackets:
        if cur <= b_size:
            return rate
        cur -= b_size

    return 0.37


def calc_fed_cg_tax(gains: float, ordinary_gross: float, inf_mult: float = 1.0, is_single_filer: bool = False) -> float:
    sd = (14600.0 if is_single_filer else 29200.0) * inf_mult
    ord_taxable = max(0.0, ordinary_gross - sd)
    rem_sd = max(0.0, sd - ordinary_gross)
    taxable_gains = max(0.0, gains - rem_sd)

    if taxable_gains <= 0:
        return 0.0

    b0_limit = (47025.0 if is_single_filer else 94050.0) * inf_mult
    b15_limit = (518900.0 if is_single_filer else 583750.0) * inf_mult
    tax = 0.0

    space_0 = max(0.0, b0_limit - ord_taxable)
    gain_0 = min(taxable_gains, space_0)
    rem_gains = taxable_gains - gain_0

    if rem_gains <= 0:
        return float(tax)

    space_15 = max(0.0, b15_limit - max(ord_taxable, b0_limit))
    gain_15 = min(rem_gains, space_15)
    tax += gain_15 * 0.15
    rem_gains -= gain_15

    if rem_gains <= 0:
        return float(tax)

    tax += rem_gains * 0.20
    return float(tax)


def calc_taxable_ss(ss_amount: float, magi: float, is_single_filer: bool) -> float:
    if ss_amount <= 0.0:
        return 0.0

    t1 = 25000.0 if is_single_filer else 32000.0
    t2 = 34000.0 if is_single_filer else 44000.0
    prov_inc = magi + 0.50 * ss_amount

    if prov_inc <= t1:
        return 0.0

    half_ss = 0.50 * ss_amount
    tier1_taxable = min(0.50 * (prov_inc - t1), half_ss)

    if prov_inc <= t2:
        return float(min(tier1_taxable, 0.85 * ss_amount))

    tier2_base = min(half_ss, 4500.0 if is_single_filer else 6000.0)
    taxable_raw = 0.85 * (prov_inc - t2) + tier2_base
    return float(min(taxable_raw, 0.85 * ss_amount))


def get_irmaa_cliffs(inf_mult: float = 1.0, is_single_filer: bool = False) -> List[float]:
    """Return Medicare IRMAA MAGI bracket ceilings for the household filing status."""
    bases = [103000.0, 129000.0, 161000.0, 193000.0, 500000.0] if is_single_filer else [
        206000.0, 258000.0, 322000.0, 386000.0, 750000.0
    ]
    return [b * inf_mult for b in bases]


def calc_irmaa_surcharge(magi: float, inf_mult: float = 1.0, is_single_filer: bool = False) -> float:
    t1, t2, t3, t4, t5 = get_irmaa_cliffs(inf_mult, is_single_filer)

    mult = 1.0 if is_single_filer else 2.0

    if magi <= t1:
        return 0.0
    elif magi <= t2:
        return 838.80 * mult * inf_mult
    elif magi <= t3:
        return 2096.40 * mult * inf_mult
    elif magi <= t4:
        return 3354.00 * mult * inf_mult
    elif magi <= t5:
        return 4611.60 * mult * inf_mult
    else:
        return 5031.60 * mult * inf_mult


def calc_aca_fpl(inf_mult: float = 1.0, is_single_filer: bool = False) -> float:
    """Return the Federal Poverty Level (2024 HHS baseline) indexed by inflation."""
    return (15060.0 if is_single_filer else 20440.0) * inf_mult


def get_aca_cliffs(
    inf_mult: float = 1.0,
    is_single_filer: bool = False,
    enforce_cliff: bool = True
) -> List[float]:
    """Return key ACA Federal Poverty Level MAGI thresholds for optimization targets."""
    fpl = calc_aca_fpl(inf_mult, is_single_filer)
    multipliers = [1.01, 1.33, 1.50, 2.00, 2.50, 3.00, 3.99] if enforce_cliff else [
        1.01, 1.50, 2.00, 2.50, 3.00, 4.00
    ]
    return [fpl * m for m in multipliers]


def calc_aca_subsidy_and_net(
    magi: float,
    bench_premium: float,
    inf_mult: float = 1.0,
    is_single_filer: bool = False,
    enforce_cliff: bool = True
) -> Tuple[float, float]:
    """Calculate annual ACA Premium Tax Credit subsidy and net out-of-pocket premium.

    Below 100% FPL, marketplace Premium Tax Credits are unavailable. When enforce_cliff
    is True, applies the statutory IRC Sec. 36B table with a hard 400% FPL cutoff. When
    False, applies the enhanced 0% to 8.5% MAGI cap schedule.
    """
    if bench_premium <= 0.0:
        return 0.0, 0.0

    fpl = calc_aca_fpl(inf_mult, is_single_filer)
    if fpl <= 0.0 or magi < fpl:
        return 0.0, float(bench_premium)

    ratio = magi / fpl
    if enforce_cliff:
        if ratio > 4.0:
            return 0.0, float(bench_premium)
        if ratio < 1.33:
            pct = 0.02
        elif ratio < 1.50:
            pct = 0.03 + ((ratio - 1.33) / 0.17) * 0.01
        elif ratio < 2.00:
            pct = 0.04 + ((ratio - 1.50) / 0.50) * 0.023
        elif ratio < 2.50:
            pct = 0.063 + ((ratio - 2.00) / 0.50) * 0.0175
        elif ratio < 3.00:
            pct = 0.0805 + ((ratio - 2.50) / 0.50) * 0.0145
        else:
            pct = 0.095
    else:
        if ratio <= 1.50:
            pct = 0.0
        elif ratio <= 2.00:
            pct = ((ratio - 1.50) / 0.50) * 0.02
        elif ratio <= 2.50:
            pct = 0.02 + ((ratio - 2.00) / 0.50) * 0.02
        elif ratio <= 3.00:
            pct = 0.04 + ((ratio - 2.50) / 0.50) * 0.02
        elif ratio <= 4.00:
            pct = 0.06 + ((ratio - 3.00) / 1.00) * 0.025
        else:
            pct = 0.085

    expected_contrib = magi * pct
    subsidy = max(0.0, bench_premium - expected_contrib)
    net_prem = max(0.0, bench_premium - subsidy)
    return float(subsidy), float(net_prem)


@lru_cache(maxsize=4096)
def get_gross_for_net_total(
    current_spend: float,
    ss_amount: float,
    state_tax_dec: float,
    state_exempts: bool,
    is_single_filer: bool,
    inf_mult: float = 1.0,
    is_penalized: bool = False,
    pen_pct: float = 0.10
) -> float:
    def net_cash_total(g: float) -> float:
        taxable_ss = calc_taxable_ss(ss_amount, g, is_single_filer)
        fed_tax = calc_fed_tax(g + taxable_ss, inf_mult, is_single_filer)
        penalty = (g * pen_pct) if is_penalized else 0.0
        state_tax = 0.0 if state_exempts else (g * state_tax_dec)
        return (g + ss_amount) - fed_tax - penalty - state_tax

    if net_cash_total(0.0) >= current_spend:
        return 0.0

    try:
        res = opt.root_scalar(lambda g: net_cash_total(g) - current_spend, bracket=[0.0, current_spend * 3.0])
        return float(res.root)
    except ValueError:
        return float(current_spend * 1.5)


def get_smile_spending(age: int, base: float) -> float:
    if age <= 65:
        return base
    elif age <= 75:
        return base * (1.0 - 0.015 * (age - 65))
    elif age <= 85:
        return base * (0.85 - 0.005 * (age - 75))
    elif age <= 95:
        return base * (0.80 + 0.010 * (age - 85))
    else:
        return base * 0.90


def get_glide_return_custom(age: int, glide_retire_age: int, pre_ret: float, post_ret: float, profile: str) -> float:
    if profile == "No Glide (Abrupt Drop)":
        return pre_ret if age < glide_retire_age else post_ret

    ytr = glide_retire_age - age

    if profile == "Safe (Standard TDF)":
        start_ytr, end_ytr = 25, -7
    elif profile == "Moderate (Taxable Bridge)":
        start_ytr, end_ytr = 15, -10
    elif profile == "Delayed (Roth Heritage)":
        start_ytr, end_ytr = 0, -20
    else:
        return pre_ret if age < glide_retire_age else post_ret

    if ytr >= start_ytr:
        return pre_ret
    elif ytr <= end_ytr:
        return post_ret
    else:
        window = start_ytr - end_ytr
        progress = (start_ytr - ytr) / window
        return float(pre_ret - (pre_ret - post_ret) * progress)


def get_rmd_divisor(age: int) -> float:
    irs_table = {
        72: 27.4,
        73: 26.5,
        74: 25.5,
        75: 24.6,
        76: 23.7,
        77: 22.9,
        78: 22.0,
        79: 21.1,
        80: 20.2,
        81: 19.4,
        82: 18.5,
        83: 17.7,
        84: 16.8,
        85: 16.0,
        86: 15.2,
        87: 14.4,
        88: 13.7,
        89: 12.9,
        90: 12.2,
        91: 11.5,
        92: 10.8,
        93: 10.1,
        94: 9.5,
        95: 8.9,
        96: 8.4,
        97: 7.8,
        98: 7.3,
        99: 6.8,
        100: 6.4,
        101: 6.0,
        102: 5.6,
        103: 5.2,
        104: 4.9,
        105: 4.6,
        106: 4.3,
        107: 4.1,
        108: 3.9,
        109: 3.7,
        110: 3.5,
        111: 3.4,
        112: 3.3,
        113: 3.1,
        114: 3.0,
        115: 2.9,
        116: 2.8,
        117: 2.7,
        118: 2.5,
        119: 2.3,
        120: 2.0
    }

    if age < 72:
        return 999.0

    if age > 120:
        return max(1.0, 2.0 - (0.1 * (age - 120)))

    return float(irs_table.get(age, 2.0))


def withdraw_proportional(target: float, b1: float, b2: float) -> Tuple[float, float]:
    total = b1 + b2

    if total <= 0:
        return 0.0, 0.0

    if target >= total:
        return b1, b2

    d1_target = target * (b1 / total)
    return d1_target, target - d1_target


def withdraw_from_dual_brokerage_dynamic(
    net_needed: float,
    b1: float,
    basis1: float,
    b2: float,
    basis2: float,
    ordinary_gross: float,
    ss_amount: float,
    state_tax_dec: float,
    inf_mult: float,
    is_single_filer: bool,
    allow_neg: bool,
    prior_gains: float = 0.0,
) -> Tuple[float, float, float, float, float, float, float, float, float]:
    total_bal = b1 + b2

    if total_bal <= 0:
        if allow_neg:
            if is_single_filer:
                return net_needed, 0.0, 0.0, 0.0, 0.0, b1 - net_needed, basis1, 0.0, 0.0
            return (
                net_needed,
                0.0,
                0.0,
                0.0,
                0.0,
                b1 - (net_needed / 2.0),
                basis1,
                b2 - (net_needed / 2.0),
                basis2
            )
        return 0.0, 0.0, 0.0, 0.0, 0.0, b1, basis1, b2, basis2

    ratio1 = b1 / total_bal
    ratio2 = 1.0 - ratio1

    gr1 = max(0.0, (b1 - basis1) / b1) if b1 > 0 else 0.0
    gr2 = max(0.0, (b2 - basis2) / b2) if b2 > 0 else 0.0

    base_ss_tax = calc_taxable_ss(ss_amount, ordinary_gross + prior_gains, is_single_filer)
    base_ord_tax = calc_fed_tax(ordinary_gross + base_ss_tax, inf_mult, is_single_filer)
    base_cg_tax = (
        calc_fed_cg_tax(prior_gains, ordinary_gross + base_ss_tax, inf_mult, is_single_filer)
        if prior_gains > 0.0
        else 0.0
    )

    def net_yield(gross_draw: float) -> float:
        clamped_gross = min(gross_draw, total_bal)
        gains = clamped_gross * ((ratio1 * gr1) + (ratio2 * gr2))

        new_taxable_ss = calc_taxable_ss(ss_amount, ordinary_gross + prior_gains + gains, is_single_filer)
        new_ord_tax = calc_fed_tax(ordinary_gross + new_taxable_ss, inf_mult, is_single_filer)

        marginal_ord_tax = new_ord_tax - base_ord_tax
        fed_cg_tax = calc_fed_cg_tax(
            prior_gains + gains, ordinary_gross + new_taxable_ss, inf_mult, is_single_filer
        ) - base_cg_tax
        state_cg_tax = gains * state_tax_dec

        return gross_draw - fed_cg_tax - state_cg_tax - marginal_ord_tax

    max_net = net_yield(total_bal)

    if net_needed <= max_net:
        f_lo = net_yield(net_needed) - net_needed
        if f_lo >= 0.0:
            target_gross = net_needed
        else:
            lo, hi = net_needed, total_bal
            f_hi = max_net - net_needed
            target_gross = hi
            last_side = 0
            for _ in range(32):
                if hi - lo < 1e-4 or abs(f_hi - f_lo) < 1e-9:
                    target_gross = 0.5 * (lo + hi)
                    break
                mid = lo - f_lo * (hi - lo) / (f_hi - f_lo)
                if mid <= lo + 1e-7 or mid >= hi - 1e-7:
                    mid = 0.5 * (lo + hi)
                f_mid = net_yield(mid) - net_needed
                if abs(f_mid) < 1e-3:
                    target_gross = mid
                    break
                if f_mid < 0.0:
                    lo, f_lo = mid, f_mid
                    if last_side == -1:
                        f_hi *= 0.5
                    last_side = -1
                else:
                    hi, f_hi = mid, f_mid
                    if last_side == 1:
                        f_lo *= 0.5
                    last_side = 1
            else:
                target_gross = 0.5 * (lo + hi)

        d1_draw = target_gross * ratio1
        d2_draw = target_gross * ratio2
        gains_realized = (d1_draw * gr1) + (d2_draw * gr2)

        new_taxable_ss = calc_taxable_ss(ss_amount, ordinary_gross + prior_gains + gains_realized, is_single_filer)
        new_ord_tax = calc_fed_tax(ordinary_gross + new_taxable_ss, inf_mult, is_single_filer)
        marginal_ord = new_ord_tax - base_ord_tax

        fed_tax = calc_fed_cg_tax(
            prior_gains + gains_realized, ordinary_gross + new_taxable_ss, inf_mult, is_single_filer
        ) - base_cg_tax
        state_tax = gains_realized * state_tax_dec
        net_provided = net_needed
    else:
        target_gross = total_bal
        d1_draw = b1
        d2_draw = b2
        gains_realized = (d1_draw * gr1) + (d2_draw * gr2)

        new_taxable_ss = calc_taxable_ss(ss_amount, ordinary_gross + prior_gains + gains_realized, is_single_filer)
        new_ord_tax = calc_fed_tax(ordinary_gross + new_taxable_ss, inf_mult, is_single_filer)
        marginal_ord = new_ord_tax - base_ord_tax

        fed_tax = calc_fed_cg_tax(
            prior_gains + gains_realized, ordinary_gross + new_taxable_ss, inf_mult, is_single_filer
        ) - base_cg_tax
        state_tax = gains_realized * state_tax_dec
        net_provided = max_net

        if allow_neg:
            shortfall = net_needed - max_net
            if is_single_filer:
                d1_draw += shortfall
            else:
                d1_draw += shortfall / 2.0
                d2_draw += shortfall / 2.0
            net_provided = net_needed

    nb1 = b1 - d1_draw
    nbasis1 = max(0.0, basis1 - (d1_draw * (basis1 / b1))) if b1 > 0 else max(0.0, basis1)

    nb2 = b2 - d2_draw
    nbasis2 = max(0.0, basis2 - (d2_draw * (basis2 / b2))) if b2 > 0 else max(0.0, basis2)

    return (
        float(net_provided),
        float(fed_tax),
        float(state_tax),
        float(marginal_ord),
        float(gains_realized),
        float(nb1),
        float(nbasis1),
        float(nb2),
        float(nbasis2)
    )
