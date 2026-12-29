# Auto-Optimized Retirement Engine — User Manual

Welcome to the **Auto-Optimized Retirement Engine**. This guide explains how to use every part of the dashboard, how the engine models your savings, taxes, and retirement withdrawals behind the scenes, and what assumptions to keep in mind when interpreting your results.

---

## 1. Quick-Start Guide: Using the Dashboard

### Step 1: Configure Location & Statutory Rules (Left Sidebar)
Click the sidebar arrow (`>`) in the top-left corner to open the settings panel:
* **Profile Management:**
  * **Upload my_profile.json:** Load a previously saved plan to restore all of your settings immediately.
  * **Save Current Profile:** Download your current inputs, state settings, and account selections as a `my_profile.json` file for future sessions.
  * **Revert to Defaults:** Reset all inputs and settings back to the generic baseline couple.
* **State & Local Taxes:**
  * Choose your **State of Residence**. The nine states without a state wage/income tax (Alaska, Florida, Nevada, New Hampshire, South Dakota, Tennessee, Texas, Washington, and Wyoming) automatically set state and local tax inputs to `0%`.
  * Adjust **Effective State Income Tax (%)**, whether your **State Exempts Retirement Income** (pre-tax 401(k)/IRA distributions), and **Local Earned Income Tax (EIT) (%)** on working wages.
* **Statutory Age Limits:**
  * **RMD Start Age** (default `75`): Age when mandatory IRS Required Minimum Distributions begin.
  * **Early Withdrawal Penalty Age** (default `60`, representing age 59½, or `55` for the Rule of 55) and **Early Withdrawal Penalty (%)** (default `10%`).

### Step 2: Enter Your Household & Financial Inputs
Use the top navigation buttons in the **Retirement Dashboard** tab (one section opens at a time):
* **⚙️ Global & Accounts:** Choose **1 Person** (Single) or **2 People** (Married Filing Jointly), toggle the **Retirement Spending Smile**, **Model Inflation (Nominal Dollars & CPI)**, and **Calculate Medicare IRMAA Surcharges (Age 65+)**, and check only the account types your household uses. Unchecked account tabs are hidden automatically.
* **💵 Salaries:** Enter each person's base salary, annual cash bonus, and expected annual percentage raise.
* **🎯 Macro, SS & Returns:** Set your **Current Age**, **Retirement Age**, **Target Lifespan**, and **Target Gross Ret. Spend ($)**, configure **Social Security Benefits**, and choose your **Return Assumption Strategy** (either one **Unified Portfolio** or separate returns and glide paths under **Asset Location (By Tax Bucket)**).
* **🏦 Pre-Tax (401k/IRA)**, **🛡️ Post-Tax (Roth)**, and **📈 Taxable (Brokerage):** Enter current balances, employee/employer contributions, and whether to **Roll Roth 401(k) into Roth IRA at Retirement**.

### Step 3: Interpret Your Results
* **Top KPI Strip:** Review **Portfolio at Retirement**, **Balance at Death**, **Total Social Security**, **Depletion Age** (`Never` if your money lasts through your target lifespan), and **Max Spend (Die at $0)**.
* **Charts:**
  * **Account Balances Over Time** shows every active account stacked across your lifetime, with a vertical dashed line marking retirement.
  * **Account Mix: Retirement vs. Death** compares your Pre-Tax, Post-Tax (Roth), and Taxable (Brokerage) split at retirement versus at your target lifespan.
* **Detail Tabs:**
  * **💰 Monthly Savings & Tax Arbitrage:** Breaks down monthly employee savings, employer matches/flat contributions, per-account monthly tax impact, and compares your **Current Federal Marginal Bracket** against your projected **Effective Retirement Tax Rate** to highlight whether Traditional or Roth contributions are more tax-efficient.
  * **🧮 Taxes, Solvers & Strategy:** Click **Calculate Maximum Spend Limits** to solve for the highest sustainable spending that either finishes at `$0` or preserves your retirement principal, and inspect lifetime retirement tax totals, Roth conversions, IRMAA surcharges, and RMD overflows.
  * **📋 Year-by-Year Ledger:** Displays the complete annual cash-flow table (`Beginning + Additions - Withdrawals + Growth = Ending`) alongside taxes, RMDs, Social Security, and individual account balances for every year.

### Step 4: Stress-Test Against Market Volatility
Open the **Monte Carlo Stress Test** tab to test how your plan holds up when investment returns vary unpredictably from year to year (especially **Sequence of Returns Risk** right around retirement). Set **Number of Simulations** (`100–1,000`), **Pre-Retirement Volatility (Standard Deviation %)**, and **Post-Retirement Volatility (Standard Deviation %)**, then click **Run Monte Carlo Simulation** to view your **Probability of Success**, **Median Terminal Balance**, and 10th / 50th / 90th percentile portfolio curves.

---

## 2. How the Model Performs Its Calculations

### 2.1 Converting Your Target Income into Annual Spending
* **Gross-to-Net Baseline:** Your **Target Gross Ret. Spend ($)** is converted into a baseline after-tax spending target in today's dollars by deducting federal ordinary income tax (using the 2024 brackets and standard deduction for Single or Married Filing Jointly) and, unless **State Exempts Retirement Income** is checked, your effective state income tax rate.
* **Retirement Spending Smile:** When **Use Retirement Spending Smile** is enabled, your baseline net spending adjusts by age to reflect typical lifestyle changes:
  * **Age 65 and under:** `100%` of baseline spending ("Go-Go" years)
  * **Ages 66–75:** Gradually decreases by `1.5%` per year down to `85%` at age 75
  * **Ages 76–85:** Gradually decreases by `0.5%` per year down to `80%` at age 85 ("Slow-Go" years)
  * **Ages 86–95:** Gradually increases by `1.0%` per year up to `90%` at age 95 ("Care" years)
  * **Age 96+:** Remains at `90%` of baseline spending

### 2.2 Real Dollars vs. Inflation-Adjusted (Nominal) Dollars
* **When Inflation Modeling is OFF:** Every figure—returns, balances, spending, Social Security, and taxes—is expressed in **constant today's dollars** (purchasing power).
* **When Inflation Modeling is ON:** Using your **CPI Inflation Rate (%)**, the model compounds prices each year from your current age:
  * Investment returns entered as real returns are converted into nominal annual returns (`(1 + Real Return) × (1 + Inflation) - 1`).
  * Retirement spending and Social Security payouts scale up each year with inflation.
  * Federal income tax brackets, standard deductions, capital gains thresholds, and Medicare IRMAA thresholds also index with inflation so your plan does not suffer artificial "bracket creep." *(By law, Social Security provisional-income tax thresholds are not indexed for inflation and remain fixed in nominal dollars.)*

### 2.3 Investment Returns & Glide Profiles
Depending on your **Glide Profile**, annual returns smoothly transition from your **Pre-Ret** return to your **Post-Ret** return as you approach and enter retirement:
* **Safe (Standard TDF):** Transitions linearly from 25 years before retirement until 7 years after retirement.
* **Moderate (Taxable Bridge):** Transitions linearly from 15 years before retirement until 10 years after retirement.
* **Delayed (Roth Heritage):** Stays at the pre-retirement return all the way to retirement, then transitions over the first 20 years of retirement.
* **No Glide (Abrupt Drop):** Uses the pre-retirement return while working and switches immediately to the post-retirement return at retirement.

In **Unified Portfolio** mode, all accounts share one return and glide path. In **Asset Location (By Tax Bucket)** mode, Pre-Tax, Roth, and Taxable Brokerage each follow their own return targets and glide profile.

### 2.4 Working Years (Accumulation)
* **401(k) Contributions & Matches:** Employee percentage contributions and employer matches apply to **base salary** (which grows each year by your annual raise percentage), plus any fixed annual flat employer bonus.
* **IRA & Brokerage Contributions:** Monthly amounts are multiplied by 12 each year. Taxable brokerage contributions also increase your **cost basis** dollar-for-dollar so only actual investment gains are taxed when sold later.
* **Compounding:** Working-year contributions are added at the start of the year and earn the full year's investment return.
* **Roth 401(k) Rollover:** If enabled, each person's Roth 401(k) balance is automatically rolled into their Roth IRA at retirement age.

### 2.5 Social Security Benefits & Taxation
* **Default Benefit Estimate:** Before you enter a custom figure, **FRA Base ($/mo)** is estimated from your starting salary and bonus using the Social Security bend-point formula.
* **Claiming Age Adjustments:** Claiming before Full Retirement Age (`67`) permanently reduces benefits (down to `70%` at age `62`), while delaying past `67` adds `8%` per year in delayed retirement credits (up to `124%` at age `70`).
* **Benefit Payout Projection:** Scales scheduled benefits to `100%`, `78%` (2032 SSA depletion estimate), or `74%` (2032 CBO depletion estimate).
* **Taxation:** Between `0%` and `85%` of your Social Security benefit becomes federally taxable depending on your **provisional income** (`Other Taxable Income + Capital Gains + 50% of Social Security`) relative to statutory thresholds (`$25,000 / $34,000` for Single; `$32,000 / $44,000` for Married Filing Jointly).

### 2.6 The Three-Phase Retirement Withdrawal Strategy
During retirement, annual spending, taxes, and any IRMAA surcharges are withdrawn before applying that year's investment growth to the remaining balances:

1. **Phase 1 — Early Retirement / Penalty Years (Before Penalty Age):**
   * Social Security (if active) funds living expenses first; any after-tax surplus is invested in your Taxable Brokerage (increasing cost basis).
   * To avoid early withdrawal penalties on Traditional accounts, any remaining spending need is drawn **first from Roth accounts**, **second from Taxable Brokerage** (solving dynamically for capital gains taxes and any Social Security tax interaction), and **only from Traditional accounts as a last resort** (accounting for ordinary income tax, applicable state tax, and the early withdrawal penalty).
2. **Phase 2 — Levelized Drawdown (Penalty Age through Age Before RMDs):**
   * Instead of leaving pre-tax money untouched until RMDs force large tax spikes, the engine calculates a **levelized annual payout** that smoothly amortizes your Traditional balance over your remaining target lifespan.
   * Each year it withdraws enough from Traditional accounts to cover the greater of your spending need or that levelized target.
   * **Automatic Roth Conversions:** If your levelized Traditional withdrawal plus Social Security provides more after-tax cash than you need to spend, the surplus from your Traditional withdrawal is automatically swept into your **Roth IRA** as a tax-free growth conversion (split evenly between spouses for couples). Any extra surplus beyond that goes to Taxable Brokerage.
   * If Traditional withdrawals and Social Security do not fully cover your spending, the gap is filled from **Roth** first, then **Taxable Brokerage**.
3. **Phase 3 — Required Minimum Distributions (RMD Start Age and Beyond):**
   * Calculates mandatory IRS distributions by dividing your starting Traditional balance by the IRS Uniform Lifetime Table life-expectancy factor for your age (e.g., `24.6` at age 75, `20.2` at 80, `12.2` at 90).
   * Withdraws at least the greater of your RMD, the levelized amount, or your spending need.
   * **RMD Overflows:** Once RMDs begin, excess after-tax distributions above your spending need can no longer be converted to Roth and are instead invested in your **Taxable Brokerage**, establishing new cost basis.

### 2.7 Capital Gains, Medicare IRMAA & Maximum Spend Solvers
* **Taxable Brokerage Withdrawals:** Whenever cash is drawn from Brokerage, the engine calculates the embedded gain ratio `(Balance - Basis) / Balance` across both spouses' accounts proportionally, stacks realized gains onto ordinary income across the `0%`, `15%`, and `20%` federal long-term capital gains brackets, applies state tax on gains, accounts for any extra Social Security benefits pulled into taxation, and reduces remaining cost basis proportionally.
* **Medicare IRMAA Surcharges:** When enabled for age `65+`, the engine checks your Modified Adjusted Gross Income (`Ordinary Income + Realized Capital Gains + Taxable Social Security`) against the 5 federal IRMAA brackets (for Single or Married Filing Jointly) and pays any required Part B and Part D surcharges from Roth first, then Taxable Brokerage.
* **Maximum Spend Solvers:**
  * **Max Spend (Die at $0):** Searches for the highest gross annual retirement income target that brings your total portfolio to `$0` at your **Target Lifespan**.
  * **Stable Spend (Preserve Principal):** Searches for the highest gross annual retirement income target that ends at your **Target Lifespan** with the exact same total balance you had at retirement.
* **Monte Carlo Simulations:** Each trial generates randomized annual returns for each tax bucket using a normal distribution centered on that year's glide-path return with your chosen pre- or post-retirement volatility. A simulation counts as a success if your portfolio balance at your **Target Lifespan** remains above `$0`.

---

## 3. Key Assumptions & Limitations

Keep these simplifying assumptions in mind when evaluating your plan:
1. **Annual Timing:** All additions, withdrawals, taxes, and growth occur once per year—contributions compound for the full year while working, and retirement withdrawals/taxes are deducted before annual growth is applied.
2. **2024 Federal Tax Baseline:** Ordinary income brackets, standard deductions (`$14,600` Single / `$29,200` MFJ), long-term capital gains brackets, and IRMAA tiers are modeled on 2024 federal schedules. Working-year Social Security/Medicare payroll (FICA) taxes are not deducted from retirement balances.
3. **No Automatic IRS Contribution Caps:** The dashboard does not automatically cap 401(k) or IRA contributions at annual IRS dollar limits—verify that your entered percentages and monthly amounts fit within eligible limits.
4. **State & Local Tax Rules:** State tax is modeled as a flat effective percentage. Checking **State Exempts Retirement Income** exempts Traditional withdrawals from state tax, while realized brokerage capital gains remain subject to the entered state tax rate. Local Earned Income Tax applies only to working wages, not retirement income.
5. **Brokerage Tax Treatment:** All realized brokerage gains are treated as **long-term capital gains**, and annual dividend tax drag is assumed to be reflected in your entered brokerage return.
6. **Current-Year IRMAA Evaluation:** Medicare IRMAA surcharges are evaluated using current-year MAGI rather than the IRS's 2-year lookback.
7. **Shared Household Ages:** **Current Age**, **Retirement Age**, and **Target Lifespan** apply to both people in a 2-person plan (Social Security claiming ages are configured individually).
8. **Bonuses vs. Base Raises:** Annual raises compound base salaries over working years; annual bonuses remain constant in working-year monthly tax-arbitrage estimates and initial Social Security estimates.
9. **Independent Normal Market Returns:** In the Monte Carlo tab, each tax bucket's annual return is drawn independently from a normal distribution without cross-bucket correlation or extreme fat-tail crash modeling.
