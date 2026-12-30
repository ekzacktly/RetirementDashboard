from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np
import numpy_financial as npf
import pandas as pd
import scipy.optimize as opt

from tax_engine import (
    calc_aca_fpl,
    calc_aca_subsidy_and_net,
    calc_fed_cg_tax,
    calc_fed_tax,
    calc_irmaa_surcharge,
    calc_ss_multiplier,
    calc_taxable_ss,
    get_aca_cliffs,
    get_glide_return_custom,
    get_gross_for_net_total,
    get_irmaa_cliffs,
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
    "P2 Brokerage",
    "Roth Conversions",
    "ACA Net Premium",
    "ACA Subsidy",
    "Brokerage Basis",
    "Roth Basis",
]


@dataclass
class RothState:
    """Tracks Roth 401(k)/IRA balances, contribution basis, and FIFO conversion ladder."""

    p1_401k: float
    p1_401k_basis: float
    p1_ira: float
    p1_ira_basis: float
    p1_convs: List[Tuple[int, float]]
    p2_401k: float
    p2_401k_basis: float
    p2_ira: float
    p2_ira_basis: float
    p2_convs: List[Tuple[int, float]]

    def clone(self) -> "RothState":
        return RothState(
            p1_401k=self.p1_401k,
            p1_401k_basis=self.p1_401k_basis,
            p1_ira=self.p1_ira,
            p1_ira_basis=self.p1_ira_basis,
            p1_convs=list(self.p1_convs),
            p2_401k=self.p2_401k,
            p2_401k_basis=self.p2_401k_basis,
            p2_ira=self.p2_ira,
            p2_ira_basis=self.p2_ira_basis,
            p2_convs=list(self.p2_convs),
        )

    def total(self) -> float:
        return self.p1_401k + self.p1_ira + self.p2_401k + self.p2_ira

    def total_basis(self) -> float:
        p1_conv_sum = sum(amt for _, amt in self.p1_convs)
        p2_conv_sum = sum(amt for _, amt in self.p2_convs)
        b1 = min(self.p1_401k, self.p1_401k_basis) + min(self.p1_ira, self.p1_ira_basis + p1_conv_sum)
        b2 = min(self.p2_401k, self.p2_401k_basis) + min(self.p2_ira, self.p2_ira_basis + p2_conv_sum)
        return b1 + b2

    @staticmethod
    def _seasoned_cap(ira_bal: float, ira_basis: float, convs: List[Tuple[int, float]], age: int) -> float:
        non_basis_room = max(0.0, ira_bal - ira_basis)
        seasoned = sum(amt for conv_age, amt in convs if conv_age <= age - 5)
        return min(non_basis_room, seasoned)

    @staticmethod
    def _unseasoned_cap(ira_bal: float, ira_basis: float, convs: List[Tuple[int, float]], age: int) -> float:
        seasoned = sum(amt for conv_age, amt in convs if conv_age <= age - 5)
        room = max(0.0, ira_bal - ira_basis - seasoned)
        unseasoned = sum(amt for conv_age, amt in convs if conv_age > age - 5)
        return min(room, unseasoned)

    @staticmethod
    def _consume_convs(convs: List[Tuple[int, float]], amount: float, age: int, seasoned: bool) -> List[Tuple[int, float]]:
        rem = amount
        updated: List[Tuple[int, float]] = []
        for conv_age, conv_amt in convs:
            matches = (conv_age <= age - 5) if seasoned else (conv_age > age - 5)
            if matches and rem > 0.0:
                if conv_amt <= rem + 1e-9:
                    rem -= conv_amt
                    continue
                updated.append((conv_age, conv_amt - rem))
                rem = 0.0
            else:
                updated.append((conv_age, conv_amt))
        return updated

    def penalty_free_available(self, age: int, penalty_age: int, is_single: bool) -> float:
        if age >= penalty_age:
            return self.total()
        avail = min(self.p1_ira, self.p1_ira_basis) + self._seasoned_cap(self.p1_ira, self.p1_ira_basis, self.p1_convs, age)
        if not is_single:
            avail += min(self.p2_ira, self.p2_ira_basis) + self._seasoned_cap(
                self.p2_ira, self.p2_ira_basis, self.p2_convs, age
            )
        return avail

    def _consume_ira_in_order(self, amount: float, is_p1: bool, age: int) -> None:
        """Consume Roth IRA basis, then seasoned conversions, then unseasoned conversions."""
        if amount <= 0.0:
            return
        if is_p1:
            take_b = min(amount, self.p1_ira_basis)
            self.p1_ira_basis -= take_b
            rem = amount - take_b
            if rem > 0.0 and self.p1_convs:
                s_avail = sum(a for y, a in self.p1_convs if y <= age - 5)
                take_s = min(rem, s_avail)
                if take_s > 0.0:
                    self.p1_convs = self._consume_convs(self.p1_convs, take_s, age, seasoned=True)
                    rem -= take_s
            if rem > 0.0 and self.p1_convs:
                u_avail = sum(a for y, a in self.p1_convs if y > age - 5)
                take_u = min(rem, u_avail)
                if take_u > 0.0:
                    self.p1_convs = self._consume_convs(self.p1_convs, take_u, age, seasoned=False)
        else:
            take_b = min(amount, self.p2_ira_basis)
            self.p2_ira_basis -= take_b
            rem = amount - take_b
            if rem > 0.0 and self.p2_convs:
                s_avail = sum(a for y, a in self.p2_convs if y <= age - 5)
                take_s = min(rem, s_avail)
                if take_s > 0.0:
                    self.p2_convs = self._consume_convs(self.p2_convs, take_s, age, seasoned=True)
                    rem -= take_s
            if rem > 0.0 and self.p2_convs:
                u_avail = sum(a for y, a in self.p2_convs if y > age - 5)
                take_u = min(rem, u_avail)
                if take_u > 0.0:
                    self.p2_convs = self._consume_convs(self.p2_convs, take_u, age, seasoned=False)

    def withdraw_penalty_free(self, need: float, age: int, penalty_age: int, is_single: bool) -> float:
        """Withdraw up to `need` from penalty-free and tax-free Roth tiers."""
        if need <= 0.0 or self.total() <= 0.0:
            return 0.0

        if age >= penalty_age:
            take = min(need, self.total())
            r1, r2 = withdraw_proportional(take, self.p1_401k + self.p1_ira, self.p2_401k + self.p2_ira)
            r1_401k, r1_ira = withdraw_proportional(r1, self.p1_401k, self.p1_ira)
            if self.p1_401k > 0.0 and r1_401k > 0.0:
                self.p1_401k_basis = max(0.0, self.p1_401k_basis * (1.0 - r1_401k / self.p1_401k))
            self.p1_401k -= r1_401k
            self.p1_ira -= r1_ira
            self._consume_ira_in_order(r1_ira, True, age)

            if not is_single:
                r2_401k, r2_ira = withdraw_proportional(r2, self.p2_401k, self.p2_ira)
                if self.p2_401k > 0.0 and r2_401k > 0.0:
                    self.p2_401k_basis = max(0.0, self.p2_401k_basis * (1.0 - r2_401k / self.p2_401k))
                self.p2_401k -= r2_401k
                self.p2_ira -= r2_ira
                self._consume_ira_in_order(r2_ira, False, age)
            return take

        taken = 0.0
        # 1. Original contribution basis (FIFO, tax- and penalty-free at any age)
        b1_cap = min(self.p1_ira, self.p1_ira_basis)
        b2_cap = min(self.p2_ira, self.p2_ira_basis) if not is_single else 0.0
        take_b = min(need, b1_cap + b2_cap)
        if take_b > 0.0:
            d1, d2 = withdraw_proportional(take_b, b1_cap, b2_cap)
            self.p1_ira -= d1
            self.p1_ira_basis -= d1
            if not is_single:
                self.p2_ira -= d2
                self.p2_ira_basis -= d2
            taken += take_b
            need -= take_b

        # 2. Seasoned conversion principal (>= 5 tax years old)
        if need > 0.0:
            s1_cap = self._seasoned_cap(self.p1_ira, self.p1_ira_basis, self.p1_convs, age)
            s2_cap = self._seasoned_cap(self.p2_ira, self.p2_ira_basis, self.p2_convs, age) if not is_single else 0.0
            take_s = min(need, s1_cap + s2_cap)
            if take_s > 0.0:
                d1, d2 = withdraw_proportional(take_s, s1_cap, s2_cap)
                self.p1_ira -= d1
                self.p1_convs = self._consume_convs(self.p1_convs, d1, age, seasoned=True)
                if not is_single and d2 > 0.0:
                    self.p2_ira -= d2
                    self.p2_convs = self._consume_convs(self.p2_convs, d2, age, seasoned=True)
                taken += take_s

        return taken

    def withdraw_unseasoned_convs(
        self, need: float, age: int, penalty_pct: float, is_single: bool
    ) -> Tuple[float, float, float]:
        """Withdraw from unseasoned conversions (0% income tax, early withdrawal penalty)."""
        if need <= 0.0:
            return 0.0, 0.0, 0.0
        u1 = self._unseasoned_cap(self.p1_ira, self.p1_ira_basis, self.p1_convs, age)
        u2 = self._unseasoned_cap(self.p2_ira, self.p2_ira_basis, self.p2_convs, age) if not is_single else 0.0
        cap = u1 + u2
        if cap <= 0.0:
            return 0.0, 0.0, 0.0

        gross_req = need / max(1e-6, 1.0 - penalty_pct)
        take = min(cap, gross_req)
        d1, d2 = withdraw_proportional(take, u1, u2)
        self.p1_ira -= d1
        self.p1_convs = self._consume_convs(self.p1_convs, d1, age, seasoned=False)
        if not is_single and d2 > 0.0:
            self.p2_ira -= d2
            self.p2_convs = self._consume_convs(self.p2_convs, d2, age, seasoned=False)

        pen = take * penalty_pct
        net = take - pen
        return net, take, pen

    def withdraw_early_earnings_and_401k(
        self,
        need: float,
        ord_gross_existing: float,
        gains_realized: float,
        ss_yr: float,
        inf_mult: float,
        is_single: bool,
        penalty_pct: float,
    ) -> Tuple[float, float, float, float, float]:
        """Draw from Roth 401(k) pro-rata and Roth IRA earnings before penalty_age.

        Returns (net_delivered, gross_withdrawn, taxable_earnings, marginal_ord_tax, penalty_paid).
        """
        if need <= 0.0 or self.total() <= 0.0:
            return 0.0, 0.0, 0.0, 0.0, 0.0

        net_total = 0.0
        gross_total = 0.0
        taxable_total = 0.0
        ord_tax_total = 0.0
        pen_total = 0.0

        def solve_taxed_draw(max_gross: float, earnings_frac: float, req_net: float) -> Tuple[float, float, float, float]:
            if max_gross <= 0.0 or req_net <= 0.0:
                return 0.0, 0.0, 0.0, 0.0
            base_ss_tax = calc_taxable_ss(ss_yr, ord_gross_existing + taxable_total + gains_realized, is_single)
            base_tax = calc_fed_tax(ord_gross_existing + taxable_total + base_ss_tax, inf_mult, is_single)

            def net_yield(g: float) -> float:
                earn = g * earnings_frac
                new_ss_tax = calc_taxable_ss(ss_yr, ord_gross_existing + taxable_total + earn + gains_realized, is_single)
                new_tax = calc_fed_tax(ord_gross_existing + taxable_total + earn + new_ss_tax, inf_mult, is_single)
                marg_tax = new_tax - base_tax
                pen = earn * penalty_pct
                return g - marg_tax - pen

            if net_yield(max_gross) <= req_net:
                take_g = max_gross
            else:
                try:
                    res = opt.root_scalar(lambda g: net_yield(g) - req_net, bracket=[0.0, max_gross])
                    take_g = float(res.root)
                except ValueError:
                    take_g = min(max_gross, req_net * 1.35)

            earn_out = take_g * earnings_frac
            new_ss_tax = calc_taxable_ss(ss_yr, ord_gross_existing + taxable_total + earn_out + gains_realized, is_single)
            new_tax = calc_fed_tax(ord_gross_existing + taxable_total + earn_out + new_ss_tax, inf_mult, is_single)
            marg_tax = new_tax - base_tax
            pen = earn_out * penalty_pct
            return take_g, earn_out, marg_tax, pen

        # 1. Roth 401(k) pro-rata (basis portion tax/penalty-free; earnings portion taxed + penalized)
        bal_401k = self.p1_401k + (self.p2_401k if not is_single else 0.0)
        if bal_401k > 0.0 and need > 0.0:
            basis_401k = min(self.p1_401k, self.p1_401k_basis) + (
                min(self.p2_401k, self.p2_401k_basis) if not is_single else 0.0
            )
            earn_frac = max(0.0, (bal_401k - basis_401k) / bal_401k)
            g_401k, earn_401k, tax_401k, pen_401k = solve_taxed_draw(bal_401k, earn_frac, need)
            d1, d2 = withdraw_proportional(g_401k, self.p1_401k, self.p2_401k)
            if self.p1_401k > 0.0:
                self.p1_401k_basis = max(0.0, self.p1_401k_basis * (1.0 - d1 / self.p1_401k))
            self.p1_401k -= d1
            if not is_single and self.p2_401k > 0.0:
                self.p2_401k_basis = max(0.0, self.p2_401k_basis * (1.0 - d2 / self.p2_401k))
            self.p2_401k -= d2

            net_got = g_401k - tax_401k - pen_401k
            net_total += net_got
            gross_total += g_401k
            taxable_total += earn_401k
            ord_tax_total += tax_401k
            pen_total += pen_401k
            need = max(0.0, need - net_got)

        # 2. Remaining Roth IRA earnings (100% taxable + penalty)
        bal_ira_rem = self.p1_ira + (self.p2_ira if not is_single else 0.0)
        if bal_ira_rem > 0.0 and need > 0.0:
            g_ira, earn_ira, tax_ira, pen_ira = solve_taxed_draw(bal_ira_rem, 1.0, need)
            d1, d2 = withdraw_proportional(g_ira, self.p1_ira, self.p2_ira)
            self.p1_ira -= d1
            if not is_single:
                self.p2_ira -= d2
            net_got = g_ira - tax_ira - pen_ira
            net_total += net_got
            gross_total += g_ira
            taxable_total += earn_ira
            ord_tax_total += tax_ira
            pen_total += pen_ira

        return net_total, gross_total, taxable_total, ord_tax_total, pen_total

    def add_conversion(self, conv_amount: float, age: int, is_single: bool) -> None:
        if conv_amount <= 0.0:
            return
        if is_single:
            self.p1_ira += conv_amount
            self.p1_convs.append((age, conv_amount))
        else:
            half = conv_amount / 2.0
            self.p1_ira += half
            self.p2_ira += half
            self.p1_convs.append((age, half))
            self.p2_convs.append((age, half))


def _calc_healthcare(
    magi: float,
    age: int,
    use_aca: bool,
    aca_bench_prem: float,
    aca_enforce_cliff: bool,
    use_irmaa: bool,
    inf_mult: float,
    is_single: bool,
) -> Tuple[float, float, float, float]:
    """Return (aca_subsidy, aca_net_prem, irmaa_bill, total_hc_bill)."""
    if age < 65 and use_aca:
        sub, net_prem = calc_aca_subsidy_and_net(magi, aca_bench_prem, inf_mult, is_single, aca_enforce_cliff)
        return sub, net_prem, 0.0, net_prem
    if age >= 65 and use_irmaa:
        irmaa = calc_irmaa_surcharge(magi, inf_mult, is_single)
        return 0.0, 0.0, irmaa, irmaa
    return 0.0, 0.0, 0.0, 0.0


def _build_trad_pv_params(
    age: int,
    rmd_start_age: int,
    target_lifespan: int,
    b_trad_ret: float,
    inf_mult: float,
    use_ss: bool,
    p1_fra_benefit: float,
    p1_ss_age: int,
    p2_fra_benefit: float,
    p2_ss_age: int,
    ss_multiplier_base: float,
    is_single: bool,
    use_aca: bool,
) -> Tuple[float, float]:
    """Return (trad_to_annuity_factor, expected_future_ss_real) for progressive Traditional PV."""
    if age < 65 and use_aca:
        draw_start = min(rmd_start_age, 65)
    else:
        draw_start = age + 1
    wait_yrs = max(0, draw_start - age)
    dist_yrs = max(1, target_lifespan - draw_start + 1)
    if abs(b_trad_ret) > 1e-9:
        pmt_per_dollar_at_start = float(-npf.pmt(b_trad_ret, dist_yrs, 1.0))
    else:
        pmt_per_dollar_at_start = 1.0 / dist_yrs

    # Adjust by growth over wait_yrs and RMD horizon pressure
    ann_per_current_dollar = (((1.0 + b_trad_ret) ** wait_yrs) / max(1e-9, inf_mult)) * pmt_per_dollar_at_start

    est_future_ss = 0.0
    if use_ss:
        p1_active_yrs = max(0, target_lifespan - max(draw_start, p1_ss_age) + 1)
        est_future_ss += (p1_fra_benefit * 12.0) * calc_ss_multiplier(p1_ss_age) * ss_multiplier_base * (
            p1_active_yrs / dist_yrs
        )
        if not is_single:
            p2_active_yrs = max(0, target_lifespan - max(draw_start, p2_ss_age) + 1)
            est_future_ss += (p2_fra_benefit * 12.0) * calc_ss_multiplier(p2_ss_age) * ss_multiplier_base * (
                p2_active_yrs / dist_yrs
            )

    return ann_per_current_dollar, est_future_ss


def _calc_trad_after_tax_pv(
    trad_end: float,
    ann_per_dollar: float,
    est_future_ss: float,
    ss_only_tax: float,
    ss_only_irmaa: float,
    is_single: bool,
    state_exempts_ret: bool,
    state_tax_decimal: float,
    use_irmaa: bool,
) -> float:
    """Compute progressive after-tax present value of remaining Traditional balance."""
    if trad_end <= 0.0 or ann_per_dollar <= 0.0:
        return 0.0

    ann_trad = trad_end * ann_per_dollar
    ss_with = calc_taxable_ss(est_future_ss, ann_trad, is_single)
    tax_with = calc_fed_tax(ann_trad + ss_with, 1.0, is_single)
    fed_tax_trad = max(0.0, tax_with - ss_only_tax)
    state_tax_trad = 0.0 if state_exempts_ret else (ann_trad * state_tax_decimal)

    irmaa_trad = 0.0
    if use_irmaa:
        irmaa_trad = max(0.0, calc_irmaa_surcharge(ann_trad + ss_with, 1.0, is_single) - ss_only_irmaa)

    eff_rate = min(0.55, (fed_tax_trad + state_tax_trad + irmaa_trad) / ann_trad)
    return trad_end * (1.0 - eff_rate)


def _calc_safe_brok_net_cap(
    brok_bal_tot: float,
    brok_basis_tot: float,
    ordinary_gross: float,
    ss_yr: float,
    age: int,
    use_aca: bool,
    aca_enforce_cliff: bool,
    use_irmaa: bool,
    state_tax_decimal: float,
    inf_mult: float,
    is_single: bool,
) -> float:
    """Compute max net Brokerage draw staying inside 0% federal LTCG and below ACA/IRMAA cliffs."""
    if brok_bal_tot <= 0.0:
        return 0.0
    gr = max(0.0, (brok_bal_tot - brok_basis_tot) / brok_bal_tot)
    if gr <= 1e-9:
        return brok_bal_tot * 2.0

    sd = (14600.0 if is_single else 29200.0) * inf_mult
    b0_limit = (47025.0 if is_single else 94050.0) * inf_mult
    base_ss_tax = calc_taxable_ss(ss_yr, ordinary_gross, is_single)
    base_magi = ordinary_gross + base_ss_tax

    # 0% federal LTCG gain headroom
    max_gains = max(0.0, (sd + b0_limit) - base_magi)

    # Guard ACA 400% FPL cliff
    if age < 65 and use_aca and aca_enforce_cliff:
        fpl = calc_aca_fpl(inf_mult, is_single)
        aca_cap = 4.0 * fpl - 1.0
        max_gains = min(max_gains, max(0.0, aca_cap - base_magi))

    # Guard next IRMAA cliff (accounting conservatively for SS taxation feedback)
    if age >= 65 and use_irmaa:
        for cliff in get_irmaa_cliffs(inf_mult, is_single):
            if cliff > base_magi + 1.0:
                magi_room = cliff - base_magi - 1.0
                ss_factor = 1.0 if (ss_yr <= 0.0 or base_ss_tax >= 0.85 * ss_yr - 1e-3) else 1.85
                max_gains = min(max_gains, magi_room / ss_factor)
                break

    if max_gains <= 0.0:
        return 0.0

    gross_cap = min(brok_bal_tot, max_gains / gr)
    gains_cap = gross_cap * gr
    new_ss_tax = calc_taxable_ss(ss_yr, ordinary_gross + gains_cap, is_single)
    new_ord = calc_fed_tax(ordinary_gross + new_ss_tax, inf_mult, is_single)
    base_ord = calc_fed_tax(ordinary_gross + base_ss_tax, inf_mult, is_single)
    cg_tax = calc_fed_cg_tax(gains_cap, ordinary_gross + new_ss_tax, inf_mult, is_single)
    state_cg = gains_cap * state_tax_decimal
    return max(0.0, gross_cap - (new_ord - base_ord) - cg_tax - state_cg)


def _simulate_candidate_year(
    trad_draw: float,
    strategy: str,
    age: int,
    penalty_age: int,
    rmd_start_age: int,
    target_lifespan: int,
    penalty_pct: float,
    is_single: bool,
    inf_mult: float,
    current_spend: float,
    ss_yr: float,
    rmd: float,
    trad_bal_start: float,
    roth_start: RothState,
    p1_brok_start: float,
    p1_brok_basis_start: float,
    p2_brok_start: float,
    p2_brok_basis_start: float,
    state_tax_decimal: float,
    state_exempts_ret: bool,
    use_aca: bool,
    aca_bench_prem: float,
    aca_enforce_cliff: bool,
    use_irmaa: bool,
    trad_ann_per_dollar: float,
    est_future_ss: float,
    ss_only_tax: float,
    ss_only_irmaa: float,
    b_brok_ret: float,
    allow_negative_brokerage: bool,
) -> Dict[str, Any]:
    """Evaluate a candidate Traditional withdrawal/conversion amount and spending funding blend."""
    is_penalized = age < penalty_age
    roth = roth_start.clone()
    b1, bas1 = p1_brok_start, p1_brok_basis_start
    b2, bas2 = p2_brok_start, p2_brok_basis_start

    roth_conv_gross = trad_draw if is_penalized else 0.0
    trad_spend_base = 0.0 if is_penalized else trad_draw

    base_ord_gross = trad_draw
    base_ss_tax = calc_taxable_ss(ss_yr, base_ord_gross, is_single)
    base_fed_ord = calc_fed_tax(base_ord_gross + base_ss_tax, inf_mult, is_single)
    base_state_ord = 0.0 if state_exempts_ret else (base_ord_gross * state_tax_decimal)
    base_magi = base_ord_gross + base_ss_tax

    _, _, _, hc_target = _calc_healthcare(
        base_magi, age, use_aca, aca_bench_prem, aca_enforce_cliff, use_irmaa, inf_mult, is_single
    )

    # Converge healthcare bill (ACA net premium / IRMAA) with brokerage/Roth cash funding
    final_state: Dict[str, Any] = {}
    for iteration in range(4):
        roth_it = roth_start.clone()
        b1_it, bas1_it = p1_brok_start, p1_brok_basis_start
        b2_it, bas2_it = p2_brok_start, p2_brok_basis_start

        net_from_trad_ss = trad_spend_base + ss_yr - base_fed_ord - base_state_ord - hc_target

        gains_realized = 0.0
        brok_in = 0.0
        brok_out = 0.0
        roth_in = roth_conv_gross
        roth_out = 0.0
        fed_ord_extra = 0.0
        fed_cg_tax = 0.0
        state_cg_tax = 0.0
        trad_spend_extra = 0.0
        state_trad_extra = 0.0
        roth_taxable_extra = 0.0
        penalty_paid = 0.0
        rmd_overflow_net = 0.0
        tax_living_share = base_fed_ord
        tax_roth_share = 0.0
        tax_rmd_share = 0.0
        uncovered_shortfall = 0.0

        if net_from_trad_ss >= current_spend:
            surplus = net_from_trad_ss - current_spend
            if not is_penalized and trad_draw > 0.0 and age < rmd_start_age:
                ss_only_tax = calc_fed_tax(calc_taxable_ss(ss_yr, 0.0, is_single), inf_mult, is_single)
                net_ss_only = max(0.0, ss_yr - ss_only_tax)
                net_trad_yield = max(0.0, net_from_trad_ss - net_ss_only)
                conv_surplus = min(surplus, net_trad_yield)
                roth_in += conv_surplus
                roth_conv_yr = conv_surplus
                brok_in = surplus - conv_surplus
                if net_from_trad_ss > 0.0:
                    ratio_living = current_spend / net_from_trad_ss
                    tax_living_share = base_fed_ord * ratio_living
                    tax_roth_share = base_fed_ord * (conv_surplus / net_from_trad_ss)
            elif not is_penalized and age >= rmd_start_age:
                brok_in = surplus
                rmd_overflow_net = surplus
                if net_from_trad_ss > 0.0:
                    tax_living_share = base_fed_ord * (current_spend / net_from_trad_ss)
                    tax_rmd_share = base_fed_ord * (surplus / net_from_trad_ss)
                roth_conv_yr = 0.0
            else:
                brok_in = surplus
                roth_conv_yr = roth_conv_gross
                if roth_conv_gross > 0.0:
                    tax_no_conv = calc_fed_tax(calc_taxable_ss(ss_yr, 0.0, is_single), inf_mult, is_single)
                    tax_roth_share = max(0.0, base_fed_ord - tax_no_conv)
                    tax_living_share = base_fed_ord - tax_roth_share

            if roth_in > 0.0:
                roth_it.add_conversion(roth_in, age, is_single)

            if brok_in > 0.0:
                if is_single:
                    b1_it += brok_in
                    bas1_it += brok_in
                else:
                    tot_b = b1_it + b2_it
                    r1 = b1_it / tot_b if tot_b > 0.0 else 0.5
                    b1_it += brok_in * r1
                    bas1_it += brok_in * r1
                    b2_it += brok_in * (1.0 - r1)
                    bas2_it += brok_in * (1.0 - r1)
        else:
            roth_conv_yr = roth_conv_gross
            shortfall = current_spend - net_from_trad_ss

            def draw_brok(net_req: float, safe_only: bool) -> float:
                nonlocal b1_it, bas1_it, b2_it, bas2_it, gains_realized, brok_out, fed_cg_tax, state_cg_tax, fed_ord_extra
                if net_req <= 0.0 or (b1_it + b2_it) <= 0.0:
                    return 0.0
                target_req = net_req
                if safe_only:
                    safe_cap = _calc_safe_brok_net_cap(
                        b1_it + b2_it,
                        bas1_it + bas2_it,
                        base_ord_gross + roth_taxable_extra,
                        ss_yr,
                        age,
                        use_aca,
                        aca_enforce_cliff,
                        use_irmaa,
                        state_tax_decimal,
                        inf_mult,
                        is_single,
                    )
                    target_req = min(net_req, safe_cap)
                    if target_req <= 0.0:
                        return 0.0

                (
                    net_got,
                    cg_f,
                    cg_s,
                    m_ord,
                    g_real,
                    b1_it,
                    bas1_it,
                    b2_it,
                    bas2_it,
                ) = withdraw_from_dual_brokerage_dynamic(
                    target_req,
                    b1_it,
                    bas1_it,
                    b2_it,
                    bas2_it,
                    base_ord_gross + roth_taxable_extra,
                    ss_yr,
                    state_tax_decimal,
                    inf_mult,
                    is_single,
                    False,
                    gains_realized,
                )
                brok_out += net_got + cg_f + cg_s + m_ord
                fed_cg_tax += cg_f
                state_cg_tax += cg_s
                fed_ord_extra += m_ord
                gains_realized += g_real
                return net_got

            def draw_roth_pf(net_req: float) -> float:
                nonlocal roth_out
                if net_req <= 0.0:
                    return 0.0
                got = roth_it.withdraw_penalty_free(net_req, age, penalty_age, is_single)
                roth_out += got
                return got

            if strategy == "brok_cliff_then_roth":
                shortfall -= draw_brok(shortfall, safe_only=True)
                shortfall -= draw_roth_pf(shortfall)
                shortfall -= draw_brok(shortfall, safe_only=False)
            elif strategy == "roth_then_brok":
                shortfall -= draw_roth_pf(shortfall)
                shortfall -= draw_brok(shortfall, safe_only=False)
            else:  # "brok_all_then_roth"
                shortfall -= draw_brok(shortfall, safe_only=False)
                shortfall -= draw_roth_pf(shortfall)

            # Penalized fallback if non-penalized Brokerage + Penalty-Free Roth are exhausted
            if shortfall > 1e-6 and is_penalized:
                net_u, gross_u, pen_u = roth_it.withdraw_unseasoned_convs(shortfall, age, penalty_pct, is_single)
                roth_out += gross_u
                penalty_paid += pen_u
                shortfall -= net_u

                if shortfall > 1e-6:
                    net_e, gross_e, tax_e_amt, ord_e, pen_e = roth_it.withdraw_early_earnings_and_401k(
                        shortfall,
                        base_ord_gross,
                        gains_realized,
                        ss_yr,
                        inf_mult,
                        is_single,
                        penalty_pct,
                    )
                    roth_out += gross_e
                    roth_taxable_extra += tax_e_amt
                    fed_ord_extra += ord_e
                    penalty_paid += pen_e
                    shortfall -= net_e

                rem_trad = max(0.0, trad_bal_start - trad_draw)
                if shortfall > 1e-6 and rem_trad > 0.0:
                    ord_now = base_ord_gross + roth_taxable_extra
                    ss_base_now = calc_taxable_ss(ss_yr, ord_now + gains_realized, is_single)
                    tax_base_now = calc_fed_tax(ord_now + ss_base_now, inf_mult, is_single)

                    def yield_trad(g: float) -> float:
                        ss_n = calc_taxable_ss(ss_yr, ord_now + g + gains_realized, is_single)
                        t_n = calc_fed_tax(ord_now + g + ss_n, inf_mult, is_single)
                        m_ord = t_n - tax_base_now
                        st = 0.0 if state_exempts_ret else (g * state_tax_decimal)
                        return g - m_ord - (g * penalty_pct) - st

                    if yield_trad(rem_trad) >= shortfall:
                        try:
                            res = opt.root_scalar(lambda g: yield_trad(g) - shortfall, bracket=[0.0, rem_trad])
                            take_t = float(res.root)
                        except ValueError:
                            take_t = min(rem_trad, shortfall * 1.5)
                    else:
                        take_t = rem_trad

                    ss_n = calc_taxable_ss(ss_yr, ord_now + take_t + gains_realized, is_single)
                    t_n = calc_fed_tax(ord_now + take_t + ss_n, inf_mult, is_single)
                    m_ord = t_n - tax_base_now
                    st = 0.0 if state_exempts_ret else (take_t * state_tax_decimal)
                    trad_spend_extra = take_t
                    state_trad_extra = st
                    fed_ord_extra += m_ord
                    penalty_paid += take_t * penalty_pct
                    shortfall -= (take_t - m_ord - st - take_t * penalty_pct)

            if shortfall > 1e-6:
                uncovered_shortfall = shortfall
                if allow_negative_brokerage:
                    if is_single:
                        b1_it -= shortfall
                    else:
                        b1_it -= shortfall / 2.0
                        b2_it -= shortfall / 2.0
                    brok_out += shortfall

            if roth_conv_gross > 0.0 and is_penalized:
                roth_it.add_conversion(roth_conv_gross, age, is_single)

            # Split conversion vs living tax cleanly
            if roth_conv_gross > 0.0:
                tax_no_conv = calc_fed_tax(
                    trad_spend_base + roth_taxable_extra + trad_spend_extra
                    + calc_taxable_ss(ss_yr, trad_spend_base + roth_taxable_extra + trad_spend_extra + gains_realized, is_single),
                    inf_mult,
                    is_single,
                )
                total_ord_fed_now = base_fed_ord + fed_ord_extra
                tax_roth_share = max(0.0, min(total_ord_fed_now, total_ord_fed_now - tax_no_conv))
                tax_living_share = total_ord_fed_now - tax_roth_share
            else:
                tax_living_share = base_fed_ord + fed_ord_extra

        total_ord_gross = base_ord_gross + roth_taxable_extra + trad_spend_extra
        total_ss_tax = calc_taxable_ss(ss_yr, total_ord_gross + gains_realized, is_single)
        total_magi = total_ord_gross + gains_realized + total_ss_tax
        aca_sub, aca_net, irmaa_new, hc_new = _calc_healthcare(
            total_magi, age, use_aca, aca_bench_prem, aca_enforce_cliff, use_irmaa, inf_mult, is_single
        )

        final_state = {
            "trad_out": trad_draw + trad_spend_extra,
            "roth_state": roth_it,
            "b1": b1_it,
            "bas1": bas1_it,
            "b2": b2_it,
            "bas2": bas2_it,
            "roth_in": roth_in,
            "roth_out": roth_out,
            "roth_conv_yr": roth_conv_yr,
            "brok_in": brok_in,
            "brok_out": brok_out,
            "fed_ord_tax": base_fed_ord + fed_ord_extra,
            "fed_cg_tax": fed_cg_tax,
            "state_tax": base_state_ord + state_trad_extra + state_cg_tax,
            "penalty": penalty_paid,
            "aca_subsidy": aca_sub,
            "aca_net_prem": aca_net,
            "irmaa": irmaa_new,
            "rmd_overflow_net": rmd_overflow_net,
            "tax_living": tax_living_share,
            "tax_roth": tax_roth_share,
            "tax_rmd": tax_rmd_share,
            "gains_realized": gains_realized,
        }

        if abs(hc_new - hc_target) < 1.0 or iteration == 3:
            break
        hc_target = hc_new

    # Score candidate via after-tax present-value wealth remaining at year-end
    trad_end = max(0.0, trad_bal_start - final_state["trad_out"])
    roth_end = final_state["roth_state"].total()
    brok_end = final_state["b1"] + final_state["b2"]
    brok_basis_end = final_state["bas1"] + final_state["bas2"]

    rem_years = min(25, max(0, target_lifespan - age))
    growth_factor = (1.0 + max(-0.2, b_brok_ret)) ** rem_years
    est_future_cg_rate = min(0.25, 0.075 + state_tax_decimal)
    future_brok_gains = max(0.0, brok_end - (brok_basis_end / growth_factor if growth_factor > 0 else brok_basis_end))

    trad_pv = _calc_trad_after_tax_pv(
        trad_end,
        trad_ann_per_dollar,
        est_future_ss,
        ss_only_tax,
        ss_only_irmaa,
        is_single,
        state_exempts_ret,
        state_tax_decimal,
        use_irmaa,
    )
    roth_pv = roth_end
    brok_pv = brok_end - est_future_cg_rate * future_brok_gains
    final_state["score"] = trad_pv + roth_pv + brok_pv - (uncovered_shortfall * 10.0)
    return final_state


def _optimize_retirement_year(
    age: int,
    retire_age: int,
    penalty_age: int,
    rmd_start_age: int,
    target_lifespan: int,
    penalty_pct: float,
    is_single: bool,
    inf_mult: float,
    current_spend: float,
    ss_yr: float,
    rmd: float,
    trad_bal_start: float,
    roth_start: RothState,
    p1_brok_start: float,
    p1_brok_basis_start: float,
    p2_brok_start: float,
    p2_brok_basis_start: float,
    b_trad_ret: float,
    b_brok_ret: float,
    state_tax_decimal: float,
    state_exempts_ret: bool,
    use_aca: bool,
    aca_bench_prem: float,
    aca_enforce_cliff: bool,
    use_irmaa: bool,
    use_ss: bool,
    p1_fra_benefit: float,
    p1_ss_age: int,
    p2_fra_benefit: float,
    p2_ss_age: int,
    ss_multiplier_base: float,
    allow_negative_brokerage: bool,
) -> Dict[str, Any]:
    """Select the optimal Traditional draw/conversion and spending blend for a retired year."""
    is_penalized = age < penalty_age
    min_trad = rmd if age >= rmd_start_age else 0.0
    max_trad = trad_bal_start

    trad_ann_per_dollar, est_future_ss = _build_trad_pv_params(
        age=age,
        rmd_start_age=rmd_start_age,
        target_lifespan=target_lifespan,
        b_trad_ret=b_trad_ret,
        inf_mult=inf_mult,
        use_ss=use_ss,
        p1_fra_benefit=p1_fra_benefit,
        p1_ss_age=p1_ss_age,
        p2_fra_benefit=p2_fra_benefit,
        p2_ss_age=p2_ss_age,
        ss_multiplier_base=ss_multiplier_base,
        is_single=is_single,
        use_aca=use_aca,
    )

    ss_only_magi = calc_taxable_ss(est_future_ss, 0.0, is_single)
    ss_only_tax = calc_fed_tax(ss_only_magi, 1.0, is_single)
    ss_only_irmaa = calc_irmaa_surcharge(ss_only_magi, 1.0, is_single) if use_irmaa else 0.0

    def eval_trad_candidate(cand_t: float) -> Dict[str, Any]:
        brok_pos = (p1_brok_start + p2_brok_start) > 1e-6
        roth_pf_pos = roth_start.penalty_free_available(age, penalty_age, is_single) > 1e-6
        strategies = ["brok_cliff_then_roth", "roth_then_brok", "brok_all_then_roth"] if (brok_pos and roth_pf_pos) else [
            "brok_cliff_then_roth"
        ]

        best_res: Optional[Dict[str, Any]] = None
        skip_roth_first = False
        skip_brok_all = False
        for strat in strategies:
            if strat == "roth_then_brok" and skip_roth_first:
                continue
            if strat == "brok_all_then_roth" and skip_brok_all:
                continue
            res = _simulate_candidate_year(
                trad_draw=cand_t,
                strategy=strat,
                age=age,
                penalty_age=penalty_age,
                rmd_start_age=rmd_start_age,
                target_lifespan=target_lifespan,
                penalty_pct=penalty_pct,
                is_single=is_single,
                inf_mult=inf_mult,
                current_spend=current_spend,
                ss_yr=ss_yr,
                rmd=rmd,
                trad_bal_start=trad_bal_start,
                roth_start=roth_start,
                p1_brok_start=p1_brok_start,
                p1_brok_basis_start=p1_brok_basis_start,
                p2_brok_start=p2_brok_start,
                p2_brok_basis_start=p2_brok_basis_start,
                state_tax_decimal=state_tax_decimal,
                state_exempts_ret=state_exempts_ret,
                use_aca=use_aca,
                aca_bench_prem=aca_bench_prem,
                aca_enforce_cliff=aca_enforce_cliff,
                use_irmaa=use_irmaa,
                trad_ann_per_dollar=trad_ann_per_dollar,
                est_future_ss=est_future_ss,
                ss_only_tax=ss_only_tax,
                ss_only_irmaa=ss_only_irmaa,
                b_brok_ret=b_brok_ret,
                allow_negative_brokerage=allow_negative_brokerage,
            )
            if best_res is None or res["score"] > best_res["score"]:
                best_res = res
            if strat == "brok_cliff_then_roth":
                if res["brok_out"] == 0.0 and res["roth_out"] == 0.0:
                    break
                if res["brok_out"] == 0.0:
                    skip_roth_first = True
                if res["roth_out"] == 0.0:
                    skip_brok_all = True
        assert best_res is not None
        return best_res

    # Fast path when no Traditional funds remain
    if max_trad <= min_trad + 1.0:
        return eval_trad_candidate(min_trad)

    # First run minimum Traditional draw to observe baseline realized Brokerage gains
    base_res = eval_trad_candidate(min_trad)
    est_gains = base_res["gains_realized"]
    base_pen = base_res["penalty"]

    # Build piecewise-exact candidate breakpoints for Traditional draw / Roth conversion
    sd = (14600.0 if is_single else 29200.0) * inf_mult
    ord_tops = (
        [11600.0, 47150.0, 100525.0, 191950.0] if is_single else [23200.0, 94300.0, 201050.0, 383900.0]
    )
    ltcg0_cap = sd + (47025.0 if is_single else 94050.0) * inf_mult

    raw_cands: List[float] = [min_trad, sd, ltcg0_cap, max(0.0, ltcg0_cap - est_gains)]
    for top in ord_tops:
        raw_cands.append(sd + top * inf_mult)

    years_remaining = max(1, (target_lifespan - age + 1) if age <= target_lifespan else (120 - age + 1))
    pmt = (
        float(-npf.pmt(b_trad_ret, years_remaining, trad_bal_start / inf_mult) * inf_mult)
        if abs(b_trad_ret) > 1e-9
        else (trad_bal_start / years_remaining)
    )
    raw_cands.append(pmt)

    if not is_penalized:
        gross_need = get_gross_for_net_total(
            current_spend, ss_yr, state_tax_decimal, state_exempts_ret, is_single, inf_mult, False, 0.0
        )
        raw_cands.append(gross_need)

    if age < 65 and use_aca:
        for cliff in get_aca_cliffs(inf_mult, is_single, aca_enforce_cliff):
            raw_cands.append(cliff)
            raw_cands.append(max(0.0, cliff - est_gains))
    if age >= 65 and use_irmaa:
        for cliff in get_irmaa_cliffs(inf_mult, is_single):
            adj_c = cliff - 1.0
            raw_cands.append(adj_c)
            raw_cands.append(max(0.0, adj_c - est_gains))

    # Deduplicate candidates within $50 after clamping and adjusting for SS taxation
    est_ss_tax_high = 0.85 * ss_yr if ss_yr > 0.0 else 0.0
    expanded_cands: List[float] = []
    for c in raw_cands:
        expanded_cands.append(c)
        if est_ss_tax_high > 0.0 and c > min_trad:
            expanded_cands.append(max(min_trad, c - est_ss_tax_high))

    clamped = sorted({round(min(max_trad, max(min_trad, c)), 2) for c in expanded_cands})
    deduped: List[float] = []
    for c in clamped:
        if not deduped or abs(c - deduped[-1]) >= 50.0:
            deduped.append(c)

    best = base_res
    for cand_t in deduped:
        if abs(cand_t - min_trad) < 1e-3:
            continue
        res = eval_trad_candidate(cand_t)
        # Never allow an optional Roth conversion before penalty_age to trigger early-withdrawal penalties
        if is_penalized and cand_t > min_trad and res["penalty"] > base_pen + 1.0:
            continue
        if res["score"] > best["score"] + 1e-6:
            best = res

    return best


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
    use_aca = bool(params.get("use_aca", False))
    aca_bench_prem_base = float(params.get("aca_annual_premium", 16000.0))
    aca_enforce_cliff = bool(params.get("aca_enforce_cliff", True))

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
    p1_roth_401k_start_basis = min(
        p1_roth_401k_start, float(params.get("p1_roth_401k_start_basis", p1_roth_401k_start))
    )
    p1_roth_401k_cont = params["p1_roth_401k_cont"]
    p1_roth_401k_match = params["p1_roth_401k_match"]
    p1_rollover_roth_at_retire = params["p1_rollover_roth_at_retire"]
    p1_roth_ira_start = params["p1_roth_ira_start"]
    p1_roth_ira_start_basis = min(
        p1_roth_ira_start, float(params.get("p1_roth_ira_start_basis", p1_roth_ira_start))
    )
    p1_roth_ira_mo = params["p1_roth_ira_mo"]

    p2_roth_401k_start = params["p2_roth_401k_start"]
    p2_roth_401k_start_basis = min(
        p2_roth_401k_start, float(params.get("p2_roth_401k_start_basis", p2_roth_401k_start))
    )
    p2_roth_401k_cont = params["p2_roth_401k_cont"]
    p2_roth_401k_match = params["p2_roth_401k_match"]
    p2_rollover_roth_at_retire = params["p2_rollover_roth_at_retire"]
    p2_roth_ira_start = params["p2_roth_ira_start"]
    p2_roth_ira_start_basis = min(
        p2_roth_ira_start, float(params.get("p2_roth_ira_start_basis", p2_roth_ira_start))
    )
    p2_roth_ira_mo = params["p2_roth_ira_mo"]

    p1_brok_start = params["p1_brok_start"]
    p1_brok_start_basis = max(0.0, float(params.get("p1_brok_start_basis", p1_brok_start)))
    p1_brok_mo = params["p1_brok_mo"]
    p2_brok_start = params["p2_brok_start"]
    p2_brok_start_basis = max(0.0, float(params.get("p2_brok_start_basis", p2_brok_start)))
    p2_brok_mo = params["p2_brok_mo"]

    sim_data = []

    p1_trad_401k_bal = p1_trad_401k_start
    p1_trad_ira_bal = p1_trad_ira_start
    p2_trad_401k_bal = p2_trad_401k_start if not is_single else 0.0
    p2_trad_ira_bal = p2_trad_ira_start if not is_single else 0.0

    roth_state = RothState(
        p1_401k=p1_roth_401k_start,
        p1_401k_basis=p1_roth_401k_start_basis,
        p1_ira=p1_roth_ira_start,
        p1_ira_basis=p1_roth_ira_start_basis,
        p1_convs=[],
        p2_401k=p2_roth_401k_start if not is_single else 0.0,
        p2_401k_basis=p2_roth_401k_start_basis if not is_single else 0.0,
        p2_ira=p2_roth_ira_start if not is_single else 0.0,
        p2_ira_basis=p2_roth_ira_start_basis if not is_single else 0.0,
        p2_convs=[],
    )

    p1_brok_bal = p1_brok_start
    p1_brok_basis = p1_brok_start_basis
    p2_brok_bal = p2_brok_start if not is_single else 0.0
    p2_brok_basis = p2_brok_start_basis if not is_single else 0.0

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
    total_aca_paid = 0.0
    total_aca_subsidy = 0.0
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
        roth_bal_tot_start = roth_state.total()
        brok_bal_tot_start = p1_brok_bal + p2_brok_bal
        start_year_total_bal = trad_bal_tot_start + roth_bal_tot_start + brok_bal_tot_start

        if mc_mode:
            mc_balance_history.append(start_year_total_bal)

        if return_data and dep_age == "Never" and start_year_total_bal < 1:
            dep_age = str(age)

        if age == retire_age or (age == current_age and current_age >= retire_age):
            if p1_rollover_roth_at_retire and roth_state.p1_401k > 0.0:
                roth_state.p1_ira += roth_state.p1_401k
                roth_state.p1_ira_basis += min(roth_state.p1_401k, roth_state.p1_401k_basis)
                roth_state.p1_401k = 0.0
                roth_state.p1_401k_basis = 0.0
            if not is_single and p2_rollover_roth_at_retire and roth_state.p2_401k > 0.0:
                roth_state.p2_ira += roth_state.p2_401k
                roth_state.p2_ira_basis += min(roth_state.p2_401k, roth_state.p2_401k_basis)
                roth_state.p2_401k = 0.0
                roth_state.p2_401k_basis = 0.0

            port_at_retire = start_year_total_bal
            ret_balances_dict = {
                "Trad Ending": trad_bal_tot_start,
                "Roth Ending": roth_state.total(),
                "Brok Ending": brok_bal_tot_start,
            }

        b_trad_ret = get_glide_return_custom(age, retire_age, pre_ret_trad, post_ret_trad, trad_glide_profile)
        b_roth_ret = get_glide_return_custom(age, retire_age, pre_ret_roth, post_ret_roth, roth_glide_profile)
        b_brok_ret = get_glide_return_custom(age, retire_age, pre_ret_brok, post_ret_brok, brok_glide_profile)

        if mc_mode and mc_vols:
            vol = mc_vols["pre"] if not is_retired else mc_vols["post"]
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

        current_spend = (
            get_smile_spending(age, base_net_spend)
            if use_smile_model and is_retired
            else (base_net_spend if is_retired else 0.0)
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
        roth_conv_yr = 0.0
        brok_in_yr = 0.0
        brok_out_yr = 0.0
        irmaa_yr = 0.0
        aca_net_yr = 0.0
        aca_sub_yr = 0.0
        ss_yr = 0.0
        growth_p1_trad = 0.0
        growth_p2_trad = 0.0
        growth_p1_roth = 0.0
        growth_p2_roth = 0.0
        growth_p1_brok = 0.0
        growth_p2_brok = 0.0

        if not is_retired:
            p1_trad_401k_in = (
                (curr_p1_sal * p1_trad_401k_cont)
                + (curr_p1_sal * p1_trad_401k_match)
                + p1_trad_401k_flat
            )
            p1_trad_ira_in = p1_trad_ira_mo * 12.0

            p2_trad_401k_in = (
                (curr_p2_sal * p2_trad_401k_cont)
                + (curr_p2_sal * p2_trad_401k_match)
                + p2_trad_401k_flat
            ) if not is_single else 0.0
            p2_trad_ira_in = (p2_trad_ira_mo * 12.0) if not is_single else 0.0

            growth_p1_trad = (p1_trad_401k_bal + p1_trad_401k_in + p1_trad_ira_bal + p1_trad_ira_in) * ret_trad
            growth_p2_trad = (
                (p2_trad_401k_bal + p2_trad_401k_in + p2_trad_ira_bal + p2_trad_ira_in) * ret_trad
                if not is_single
                else 0.0
            )

            p1_trad_401k_bal = (p1_trad_401k_bal + p1_trad_401k_in) * (1.0 + ret_trad)
            p1_trad_ira_bal = (p1_trad_ira_bal + p1_trad_ira_in) * (1.0 + ret_trad)
            if not is_single:
                p2_trad_401k_bal = (p2_trad_401k_bal + p2_trad_401k_in) * (1.0 + ret_trad)
                p2_trad_ira_bal = (p2_trad_ira_bal + p2_trad_ira_in) * (1.0 + ret_trad)

            p1_roth_401k_in = (curr_p1_sal * p1_roth_401k_cont) + (curr_p1_sal * p1_roth_401k_match)
            p1_roth_ira_in = p1_roth_ira_mo * 12.0

            p2_roth_401k_in = (
                (curr_p2_sal * p2_roth_401k_cont) + (curr_p2_sal * p2_roth_401k_match)
            ) if not is_single else 0.0
            p2_roth_ira_in = (p2_roth_ira_mo * 12.0) if not is_single else 0.0

            roth_state.p1_401k += p1_roth_401k_in
            roth_state.p1_401k_basis += p1_roth_401k_in
            roth_state.p1_ira += p1_roth_ira_in
            roth_state.p1_ira_basis += p1_roth_ira_in

            if not is_single:
                roth_state.p2_401k += p2_roth_401k_in
                roth_state.p2_401k_basis += p2_roth_401k_in
                roth_state.p2_ira += p2_roth_ira_in
                roth_state.p2_ira_basis += p2_roth_ira_in

            growth_p1_roth = (roth_state.p1_401k + roth_state.p1_ira) * ret_roth
            growth_p2_roth = (roth_state.p2_401k + roth_state.p2_ira) * ret_roth if not is_single else 0.0

            roth_state.p1_401k *= (1.0 + ret_roth)
            roth_state.p1_ira *= (1.0 + ret_roth)
            if not is_single:
                roth_state.p2_401k *= (1.0 + ret_roth)
                roth_state.p2_ira *= (1.0 + ret_roth)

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

        else:
            if use_ss and age >= p1_ss_age:
                ss_yr += (p1_fra_benefit * 12.0) * calc_ss_multiplier(p1_ss_age) * ss_multiplier_base
            if use_ss and not is_single and age >= p2_ss_age:
                ss_yr += (p2_fra_benefit * 12.0) * calc_ss_multiplier(p2_ss_age) * ss_multiplier_base
            if use_cpi:
                ss_yr *= inf_mult
            total_ss_received += ss_yr

            if age >= rmd_start_age and trad_bal_tot_start > 0.0:
                rmd_amt_yr = trad_bal_tot_start / get_rmd_divisor(age)

            aca_bench_yr = aca_bench_prem_base * inf_mult

            res = _optimize_retirement_year(
                age=age,
                retire_age=retire_age,
                penalty_age=penalty_age,
                rmd_start_age=rmd_start_age,
                target_lifespan=target_lifespan,
                penalty_pct=penalty_pct,
                is_single=is_single,
                inf_mult=inf_mult,
                current_spend=current_spend,
                ss_yr=ss_yr,
                rmd=rmd_amt_yr,
                trad_bal_start=trad_bal_tot_start,
                roth_start=roth_state,
                p1_brok_start=p1_brok_bal,
                p1_brok_basis_start=p1_brok_basis,
                p2_brok_start=p2_brok_bal,
                p2_brok_basis_start=p2_brok_basis,
                b_trad_ret=b_trad_ret,
                b_brok_ret=b_brok_ret,
                state_tax_decimal=state_tax_decimal,
                state_exempts_ret=state_exempts_ret,
                use_aca=use_aca,
                aca_bench_prem=aca_bench_yr,
                aca_enforce_cliff=aca_enforce_cliff,
                use_irmaa=use_irmaa,
                use_ss=use_ss,
                p1_fra_benefit=p1_fra_benefit,
                p1_ss_age=p1_ss_age,
                p2_fra_benefit=p2_fra_benefit,
                p2_ss_age=p2_ss_age,
                ss_multiplier_base=ss_multiplier_base,
                allow_negative_brokerage=allow_negative_brokerage,
            )

            pre_tax_out_yr = res["trad_out"]
            if pre_tax_out_yr > 0.0:
                t1, t2 = withdraw_proportional(
                    pre_tax_out_yr,
                    p1_trad_401k_bal + p1_trad_ira_bal,
                    p2_trad_401k_bal + p2_trad_ira_bal,
                )
                t1_401k, t1_ira = withdraw_proportional(t1, p1_trad_401k_bal, p1_trad_ira_bal)
                p1_trad_401k_bal -= t1_401k
                p1_trad_ira_bal -= t1_ira
                if not is_single:
                    t2_401k, t2_ira = withdraw_proportional(t2, p2_trad_401k_bal, p2_trad_ira_bal)
                    p2_trad_401k_bal -= t2_401k
                    p2_trad_ira_bal -= t2_ira

            roth_state = res["roth_state"]
            p1_brok_bal = res["b1"]
            p1_brok_basis = res["bas1"]
            p2_brok_bal = res["b2"]
            p2_brok_basis = res["bas2"]

            roth_in_yr = res["roth_in"]
            roth_out_yr = res["roth_out"]
            roth_conv_yr = res["roth_conv_yr"]
            brok_in_yr = res["brok_in"]
            brok_out_yr = res["brok_out"]
            fed_tax_paid_yr = res["fed_ord_tax"]
            cg_tax_paid_yr = res["fed_cg_tax"]
            state_tax_paid_yr = res["state_tax"]
            penalty_paid_yr = res["penalty"]
            aca_net_yr = res["aca_net_prem"]
            aca_sub_yr = res["aca_subsidy"]
            irmaa_yr = res["irmaa"]

            total_roth_conv_net += roth_conv_yr
            total_rmd_overflow_net += res["rmd_overflow_net"]
            total_tax_living += res["tax_living"]
            total_tax_roth += res["tax_roth"]
            total_tax_rmd += res["tax_rmd"]
            total_tax_brokerage += cg_tax_paid_yr
            total_state_tax_retired += state_tax_paid_yr
            total_penalties += penalty_paid_yr
            total_irmaa_paid += irmaa_yr
            total_aca_paid += aca_net_yr
            total_aca_subsidy += aca_sub_yr

            growth_p1_trad = (p1_trad_401k_bal + p1_trad_ira_bal) * ret_trad
            growth_p2_trad = (p2_trad_401k_bal + p2_trad_ira_bal) * ret_trad if not is_single else 0.0
            growth_p1_roth = (roth_state.p1_401k + roth_state.p1_ira) * ret_roth
            growth_p2_roth = (roth_state.p2_401k + roth_state.p2_ira) * ret_roth if not is_single else 0.0
            growth_p1_brok = p1_brok_bal * ret_brok
            growth_p2_brok = p2_brok_bal * ret_brok if not is_single else 0.0

            p1_trad_401k_bal *= (1.0 + ret_trad)
            p1_trad_ira_bal *= (1.0 + ret_trad)
            if not is_single:
                p2_trad_401k_bal *= (1.0 + ret_trad)
                p2_trad_ira_bal *= (1.0 + ret_trad)

            roth_state.p1_401k *= (1.0 + ret_roth)
            roth_state.p1_ira *= (1.0 + ret_roth)
            if not is_single:
                roth_state.p2_401k *= (1.0 + ret_roth)
                roth_state.p2_ira *= (1.0 + ret_roth)

            p1_brok_bal *= (1.0 + ret_brok)
            if not is_single:
                p2_brok_bal *= (1.0 + ret_brok)

            if is_penalized:
                status_label = "Phase 1 (Penalty)"
            elif age < rmd_start_age:
                status_label = "Phase 2 (Levelized)"
            else:
                status_label = "Phase 3 (RMDs)"

        trad_bal_tot_end = (p1_trad_401k_bal + p1_trad_ira_bal) + (p2_trad_401k_bal + p2_trad_ira_bal)
        roth_bal_tot_end = roth_state.total()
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
                round(roth_state.p1_401k),
                round(roth_state.p1_ira),
                round(p1_brok_bal),
                round(p2_trad_401k_bal),
                round(p2_trad_ira_bal),
                round(roth_state.p2_401k),
                round(roth_state.p2_ira),
                round(p2_brok_bal),
                round(roth_conv_yr),
                round(aca_net_yr),
                round(aca_sub_yr),
                round(p1_brok_basis + p2_brok_basis),
                round(roth_state.total_basis()),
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
            "tot_aca_paid": total_aca_paid,
            "tot_aca_subsidy": total_aca_subsidy,
            "tot_ss_received": total_ss_received,
            "depletion_age": dep_age,
            "retire_balances_dict": ret_balances_dict,
        }

    return float(ending_bal)


def build_results_dataframe(sim_data: List[List[Any]]) -> pd.DataFrame:
    return pd.DataFrame(sim_data, columns=LEDGER_COLUMNS)


def solve_max_spend_zero(params: Dict[str, Any]) -> float:
    try:
        res_zero = opt.root_scalar(
            lambda x: float(run_simulation(params, x, allow_negative_brokerage=True)),
            bracket=[0, 3000000],
            method="brentq",
        )
        return float(res_zero.root)
    except ValueError:
        return 0.0


def solve_max_spend_stable(params: Dict[str, Any], portfolio_at_retire_val: float) -> float:
    try:
        res_stable = opt.root_scalar(
            lambda x: float(run_simulation(params, x, allow_negative_brokerage=True)) - portfolio_at_retire_val,
            bracket=[0, 3000000],
            method="brentq",
        )
        return float(res_stable.root)
    except ValueError:
        return 0.0


def run_monte_carlo(
    params: Dict[str, Any],
    test_gross_income: float,
    n_simulations: int,
    vol_pre: float,
    vol_post: float,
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
            mc_vols=mc_vols,
        )
        if isinstance(bal_history, list):
            all_balances.append(bal_history)
            if len(bal_history) > 0 and bal_history[-1] > 0:
                successes += 1

    return all_balances, successes
