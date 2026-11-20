"""Unlevered free cash flow DCF built from a company's own SEC history."""
from dataclasses import dataclass, asdict

import numpy as np
import pandas as pd


@dataclass
class DCFAssumptions:
    risk_free: float
    beta: float
    equity_risk_premium: float = 0.050
    terminal_growth: float = 0.025
    years: int = 5
    growth_y1: float = None        # default: 3-yr historical revenue CAGR (clipped)
    ebit_margin: float = None      # default: 3-yr average
    tax_rate: float = None         # default: 3-yr average effective rate (clipped 10-30%)
    da_pct: float = None
    capex_pct: float = None
    nwc_pct: float = None
    pre_tax_cost_of_debt: float = None


def fill_defaults(a: DCFAssumptions, hist: pd.DataFrame) -> DCFAssumptions:
    h3 = hist.tail(3)
    rev = hist["revenue"]
    if a.growth_y1 is None:
        n = min(3, len(rev) - 1)
        a.growth_y1 = float(np.clip((rev.iloc[-1] / rev.iloc[-1 - n]) ** (1 / n) - 1, -0.05, 0.15))
    if a.ebit_margin is None:
        a.ebit_margin = float((h3["operating_income"] / h3["revenue"]).mean())
    if a.tax_rate is None:
        a.tax_rate = float(np.clip((h3["income_tax"] / h3["pretax_income"]).mean(), 0.10, 0.30)) \
            if h3["pretax_income"].notna().all() else 0.21
    if a.da_pct is None:
        a.da_pct = float((h3["d_and_a"] / h3["revenue"]).mean())
    if a.capex_pct is None:
        a.capex_pct = float((h3["capex"] / h3["revenue"]).mean())
    if a.nwc_pct is None:
        a.nwc_pct = float(hist["nwc"].iloc[-1] / rev.iloc[-1])
    if a.pre_tax_cost_of_debt is None:
        debt = hist["total_debt"].tail(2).mean()
        kd = hist["interest_expense"].iloc[-1] / debt if debt > 0 else np.nan
        a.pre_tax_cost_of_debt = float(np.clip(kd, a.risk_free, a.risk_free + 0.04)) if np.isfinite(kd) and kd > 0 \
            else a.risk_free + 0.015
    return a


def wacc(a: DCFAssumptions, market_cap: float, debt: float) -> dict:
    ke = a.risk_free + a.beta * a.equity_risk_premium
    kd = a.pre_tax_cost_of_debt * (1 - a.tax_rate)
    we = market_cap / (market_cap + debt)
    return {"cost_of_equity": ke, "after_tax_cost_of_debt": kd, "equity_weight": we,
            "debt_weight": 1 - we, "wacc": we * ke + (1 - we) * kd}


def project(a: DCFAssumptions, hist: pd.DataFrame) -> pd.DataFrame:
    rev0 = hist["revenue"].iloc[-1]
    growth = np.linspace(a.growth_y1, a.terminal_growth, a.years)  # fade to long-run growth
    rev = rev0 * np.cumprod(1 + growth)
    prev = np.r_[rev0, rev[:-1]]
    ebit = rev * a.ebit_margin
    nopat = ebit * (1 - a.tax_rate)
    da, capex = rev * a.da_pct, rev * a.capex_pct
    d_nwc = (rev - prev) * a.nwc_pct
    ufcf = nopat + da - capex - d_nwc
    return pd.DataFrame({"Revenue": rev, "Growth": growth, "EBIT": ebit, "NOPAT": nopat, "D&A": da,
                         "Capex": capex, "Change in NWC": d_nwc, "Unlevered FCF": ufcf},
                        index=[f"Year {i}" for i in range(1, a.years + 1)]).T


def value(proj: pd.DataFrame, r: float, g: float, net_debt: float, shares: float) -> dict:
    t = np.arange(1, proj.shape[1] + 1) - 0.5           # mid-year convention
    ufcf = proj.loc["Unlevered FCF"].values
    pv_fcf = ufcf / (1 + r) ** t
    tv = ufcf[-1] * (1 + g) / (r - g)
    pv_tv = tv / (1 + r) ** (t[-1] + 0.5)                # TV sits at end of final year
    ev = pv_fcf.sum() + pv_tv
    eq = ev - net_debt
    ebitda_n = proj.loc["EBIT"].iloc[-1] + proj.loc["D&A"].iloc[-1]
    return {"PV of FCF": pv_fcf.sum(), "Terminal value": tv, "PV of terminal value": pv_tv,
            "Enterprise value": ev, "TV % of EV": pv_tv / ev, "Less: net debt": net_debt,
            "Equity value": eq, "Value per share": eq / shares, "Implied exit EV/EBITDA": tv / ebitda_n}


def sensitivity(proj, wacc0, g0, net_debt, shares, dw=(-0.01, -0.005, 0, 0.005, 0.01), dg=(-0.01, -0.005, 0, 0.005, 0.01)):
    out = pd.DataFrame(index=[f"{wacc0+x:.1%}" for x in dw], columns=[f"{g0+y:.1%}" for y in dg], dtype=float)
    for x in dw:
        for y in dg:
            out.loc[f"{wacc0+x:.1%}", f"{g0+y:.1%}"] = value(proj, wacc0 + x, g0 + y, net_debt, shares)["Value per share"]
    out.index.name, out.columns.name = "WACC", "Terminal growth"
    return out
