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
* **⚙️ Global & Accounts:** Choose **1 Person** (Single) or **2 People** (Married Filing Jointly), toggle the **Retirement Spending Smile**, **Model Inflation (Nominal Dollars & CPI)**, **Calculate Medicare IRMAA Surcharges (Age 65+)**, and **Model Pre-65 ACA Healthcare & Subsidies** (with your **Benchmark ACA Silver Premium ($/yr)** and whether to **Enforce 400% FPL ACA Subsidy Cliff**), and check only the account types your household uses. Unchecked account tabs are hidden automatically.
* **💵 Salaries:** Enter each person's base salary, annual cash bonus, and expected annual percentage raise.
* **🎯 Macro, SS & Returns:** Set your **Current Age**, **Retirement Age**, **Target Lifespan**, and **Target Gross Ret. Spend ($)**, configure **Social Security Benefits**, and choose your **Return Assumption Strategy** (either one **Unified Portfolio** or separate returns and glide paths under **Asset Location (By Tax Bucket)**).
* **🏦 Pre-Tax (401k/IRA)**, **🛡️ Post-Tax (Roth)**, and **📈 Taxable (Brokerage):** Enter current balances, starting contribution/cost basis (so existing unrealized gains and penalty-free Roth basis are modeled accurately), employee/employer contributions, and whether to **Roll Roth 401(k) into Roth IRA at Retirement**.

### Step 3: Interpret Your Results
* **Top KPI Strip:** Review **Portfolio at Retirement**, **Balance at Death**, **Total Social Security**, **Depletion Age** (`Never` if your money lasts through your target lifespan), and **Max Spend (Die at $0)**.
* **Charts:**
  * **Account Balances Over Time** shows every active account stacked across your lifetime, with a vertical dashed line marking retirement.
  * **Account Mix: Retirement vs. Death** compares your Pre-Tax, Post-Tax (Roth), and Taxable (Brokerage) split at retirement versus at your target lifespan.
* **Detail Tabs:**
  * **💰 Monthly Savings & Tax Arbitrage:** Breaks down monthly employee savings, employer matches/flat contributions, per-account monthly tax impact, and compares your **Current Federal Marginal Bracket** against your projected **Effective Retirement Tax Rate** to highlight whether Traditional or Roth contributions are more tax-efficient.
  * **🧮 Taxes, Solvers & Strategy:** Click **Calculate Maximum Spend Limits** to solve for the highest sustainable spending that either finishes at `$0` or preserves your retirement principal, and inspect lifetime retirement tax totals, Roth conversions, Pre-65 ACA premiums and subsidies captured, IRMAA surcharges, and RMD overflows.
  * **📋 Year-by-Year Ledger:** Displays the complete annual cash-flow table (`Beginning + Additions - Withdrawals + Growth = Ending`) alongside taxes, RMDs, Social Security, Roth conversions, ACA premiums/subsidies, ending Brokerage/Roth basis, and individual account balances for every year.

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
* **IRA & Brokerage Contributions:** Monthly amounts are multiplied by 12 each year. Taxable brokerage contributions increase your **cost basis** dollar-for-dollar, and Roth IRA/401(k) contributions increase your **contribution basis** dollar-for-dollar (separate from investment earnings).
* **Compounding:** Working-year contributions are added at the start of the year and earn the full year's investment return.
* **Roth 401(k) Rollover:** If enabled, each person's Roth 401(k) balance and contribution basis are automatically rolled into their Roth IRA at retirement age—unlocking Roth IRA contribution-first withdrawal ordering instead of pro-rata earnings penalties during early retirement.

### 2.5 Social Security Benefits & Taxation
* **Default Benefit Estimate:** Before you enter a custom figure, **FRA Base ($/mo)** is estimated from your starting salary and bonus using the Social Security bend-point formula.
* **Claiming Age Adjustments:** Claiming before Full Retirement Age (`67`) permanently reduces benefits (down to `70%` at age `62`), while delaying past `67` adds `8%` per year in delayed retirement credits (up to `124%` at age `70`).
* **Benefit Payout Projection:** Scales scheduled benefits to `100%`, `78%` (2032 SSA depletion estimate), or `74%` (2032 CBO depletion estimate).
* **Taxation:** Between `0%` and `85%` of your Social Security benefit becomes federally taxable depending on your **provisional income** (`Other Taxable Income + Capital Gains + 50% of Social Security`) relative to statutory thresholds (`$25,000 / $34,000` for Single; `$32,000 / $44,000` for Married Filing Jointly).

### 2.6 Basis Tracking & Intelligent Retirement Withdrawals / Conversions
During retirement, annual spending, taxes, and any ACA/IRMAA healthcare costs are solved before applying that year's investment growth to the remaining balances. Instead of using a fixed bucket order or tying Roth conversions to the early-withdrawal penalty age, the engine optimizes your withdrawals and conversions each year based on your marginal tax brackets, cost basis, Social Security taxation, ACA subsidies, and IRMAA cliffs:

* **Basis & IRS Roth Ordering Rules:**
  * **Taxable Brokerage:** Tracks each person's cost basis separately from market balance so only the realized gain portion `(Balance − Basis) / Balance` is counted toward taxable capital gains and MAGI.
  * **Roth Accounts Before Penalty Age:** Follows IRS ordering rules—**Roth IRA original contribution basis** comes out first (`0%` tax, `0%` penalty), followed by **5-year seasoned Roth conversion principal** (`0%` tax, `0%` penalty), then **unseasoned conversion principal** (`0%` ordinary tax, early penalty applies), then **Roth 401(k) pro-rata** (if not rolled over) and **Roth IRA earnings** (ordinary tax + early penalty). From **Early Withdrawal Penalty Age** onward, all Roth withdrawals are tax- and penalty-free.
* **Decoupled, Opportunistic Roth Conversions:**
  * Converting Traditional funds to a Roth IRA does not incur the early-withdrawal penalty at any age. Before **RMD Start Age**, the engine evaluates whether converting Traditional dollars at today's marginal tax/ACA/IRMAA cost improves long-term after-tax wealth compared to letting those dollars compound into future RMD and Social Security brackets—converting at optimal tax/ACA/IRMAA breakpoints even before penalty age when non-penalized cash is available to pay the tax.
* **Smart Account Blending Across Phases:**
  1. **Early Retirement / Before Penalty Age:** Covers living expenses and conversion taxes without triggering early withdrawal penalties by blending **Taxable Brokerage** (filling `0%` federal capital gains space while staying under ACA/IRMAA cliffs) and **penalty-free Roth basis / seasoned conversions** (used to avoid expensive capital gains, Social Security tax spikes, or crossing ACA cliffs). Penalized early draws from unseasoned conversions, Roth earnings, or Traditional accounts are used only as a last resort.
  2. **Post-Penalty / Pre-RMD Years:** Draws Traditional funds up to the most tax-efficient target (covering living expenses and converting surplus into Roth IRAs), while blending **Taxable Brokerage** and **Roth** for any remaining spending so you don't spill into unnecessary tax brackets or ACA/IRMAA cliffs.
  3. **RMD Years (`RMD Start Age` and Beyond):** Enforces mandatory IRS distributions (`Traditional Balance / IRS Uniform Lifetime Divisor`), evaluates whether taking extra Traditional funds is advantageous, and sweeps any excess net RMD above spending needs into **Taxable Brokerage** (establishing new cost basis).

### 2.7 Capital Gains, ACA Subsidies, Medicare IRMAA & Maximum Spend Solvers
* **Taxable Brokerage Withdrawals:** Whenever cash is drawn from Brokerage, the engine calculates the embedded gain ratio across both spouses' accounts proportionally, stacks realized gains onto ordinary income across the `0%`, `15%`, and `20%` federal long-term capital gains brackets, applies state tax on gains, accounts for any extra Social Security benefits pulled into taxation, and reduces remaining cost basis proportionally.
* **Pre-65 ACA Healthcare & Subsidies:** When enabled for retired years under age `65`, the engine evaluates your household's Modified Adjusted Gross Income (`Ordinary Income + Realized Capital Gains + Taxable Social Security`) against the Federal Poverty Level (`$15,060` Single / `$20,440` MFJ, indexed with inflation):
  * Below `100%` FPL, marketplace Premium Tax Credits are `$0` (so the optimizer aims for at least `100%` FPL via Traditional withdrawals or Roth conversions when Traditional funds exist).
  * With **Enforce 400% FPL ACA Subsidy Cliff** checked, subsidies drop to `$0` above `400%` FPL; unchecked, expected household contributions cap smoothly at `8.5%` of MAGI.
  * Net out-of-pocket premiums (`Benchmark Premium − Subsidy`) are paid from your portfolio, and the optimizer actively protects valuable ACA cliffs by shifting excess spending to Roth or low-gain Brokerage basis.
* **Medicare IRMAA Surcharges:** When enabled for age `65+`, the engine checks your Modified Adjusted Gross Income against the 5 federal IRMAA brackets (for Single or Married Filing Jointly) and pays any required Part B and Part D surcharges while guiding Traditional/Brokerage withdrawals to avoid crossing IRMAA cliffs whenever Roth funds can top off spending.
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
6. **Current-Year ACA/IRMAA Evaluation & Basis:** ACA subsidies and Medicare IRMAA surcharges are evaluated using current-year MAGI (rather than the IRS's 2-year IRMAA lookback), and starting Roth/Brokerage basis defaults to your entered starting balance unless you customize the basis fields. Also note that Roth conversion taxes in Phase 1 are funded from available non-penalized cash flow (Social Security, Brokerage, or penalty-free Roth basis).
7. **Shared Household Ages:** **Current Age**, **Retirement Age**, and **Target Lifespan** apply to both people in a 2-person plan (Social Security claiming ages are configured individually).
8. **Bonuses vs. Base Raises:** Annual raises compound base salaries over working years; annual bonuses remain constant in working-year monthly tax-arbitrage estimates and initial Social Security estimates.
9. **Independent Normal Market Returns:** In the Monte Carlo tab, each tax bucket's annual return is drawn independently from a normal distribution without cross-bucket correlation or extreme fat-tail crash modeling.
