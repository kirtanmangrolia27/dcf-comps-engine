import numpy as np
import pandas as pd
from valuation import dcf
from valuation.sec import _series
from valuation.comps import implied_prices


def _proj(ufcf):
    n = len(ufcf)
    return pd.DataFrame({"Unlevered FCF": ufcf, "EBIT": [100.0] * n, "D&A": [10.0] * n},
                        index=[f"Year {i}" for i in range(1, n + 1)]).T


def test_flat_perpetuity_matches_closed_form():
    # constant FCF of 100 with g=0: EV = 100/r (times mid-year uplift for the explicit years)
    r = 0.10
    v = dcf.value(_proj([100.0] * 5), r, 0.0, 0, 1)
    pv_explicit = sum(100 / 1.1 ** (t - 0.5) for t in range(1, 6))
    pv_tv = (100 / r) / 1.1 ** 5
    assert abs(v["Enterprise value"] - (pv_explicit + pv_tv)) < 1e-6


def test_value_falls_as_wacc_rises():
    p = _proj([100.0, 105, 110, 115, 120])
    assert dcf.value(p, 0.08, 0.02, 0, 1)["Enterprise value"] > dcf.value(p, 0.10, 0.02, 0, 1)["Enterprise value"]


def test_wacc_weights():
    a = dcf.DCFAssumptions(risk_free=0.04, beta=1.0, equity_risk_premium=0.05, tax_rate=0.25, pre_tax_cost_of_debt=0.06)
    w = dcf.wacc(a, market_cap=75, debt=25)
    assert abs(w["wacc"] - (0.75 * 0.09 + 0.25 * 0.045)) < 1e-12


def test_sec_series_keeps_annual_10k_only_and_latest_filing():
    facts = {"facts": {"us-gaap": {"Revenues": {"units": {"USD": [
        {"start": "2023-01-01", "end": "2023-12-31", "val": 100, "form": "10-K", "filed": "2024-02-01"},
        {"start": "2023-01-01", "end": "2023-12-31", "val": 101, "form": "10-K", "filed": "2025-02-01"},  # restated
        {"start": "2023-10-01", "end": "2023-12-31", "val": 30, "form": "10-K", "filed": "2024-02-01"},   # quarter
        {"start": "2023-01-01", "end": "2023-06-30", "val": 50, "form": "10-Q", "filed": "2023-08-01"},
    ]}}}}}
    s = _series(facts, ["Revenues"], duration=True)
    assert list(s.values) == [101]


def test_implied_prices_ev_bridge():
    row = pd.Series({"_rev": 100.0, "_ebitda": 20.0, "_ni": 10.0, "_net_debt": 50.0, "_shares": 10.0})
    stats = pd.DataFrame({"EV/Revenue": [1, 2, 3], "EV/EBITDA": [5, 10, 15], "P/E": [10, 15, 20]},
                         index=["25th pct", "Median", "75th pct"])
    out = implied_prices(row, stats)
    assert out.loc["EV/EBITDA", "Mid (median)"] == (10 * 20 - 50) / 10
    assert out.loc["P/E", "High (75th)"] == 20 * 10 / 10
