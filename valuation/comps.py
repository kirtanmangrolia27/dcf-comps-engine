"""Trading comparables: multiples for a peer set and the valuation they imply for the target."""
import numpy as np
import pandas as pd

from .market import price_and_shares
from .sec import annual_financials


def comp_row(ticker):
    h = annual_financials(ticker, years=3)
    last = h.iloc[-1]
    price, shares = price_and_shares(ticker)
    mcap = price * shares
    net_debt = last["total_debt"] - last["cash"] - last["short_investments"]
    ev = mcap + net_debt
    g = h["revenue"].iloc[-1] / h["revenue"].iloc[-2] - 1
    return {"Ticker": ticker, "Name": h.attrs["name"], "Fiscal year": h.index[-1], "Price": price,
            "Market cap ($bn)": mcap / 1e9, "EV ($bn)": ev / 1e9,
            "Revenue ($bn)": last["revenue"] / 1e9, "EBITDA ($bn)": last["ebitda"] / 1e9,
            "Revenue growth": g, "EBITDA margin": last["ebitda"] / last["revenue"],
            "EV/Revenue": ev / last["revenue"], "EV/EBITDA": ev / last["ebitda"], "P/E": mcap / last["net_income"],
            "_net_debt": net_debt, "_shares": shares, "_rev": last["revenue"], "_ebitda": last["ebitda"], "_ni": last["net_income"]}


def comps_table(target, peers):
    rows = [comp_row(t) for t in [target] + list(peers)]
    df = pd.DataFrame(rows).set_index("Ticker")
    mults = ["EV/Revenue", "EV/EBITDA", "P/E"]
    peer = df.drop(index=target)
    peer = peer[(peer[mults] > 0).all(axis=1)]           # drop negative-earnings outliers
    stats = pd.DataFrame({"25th pct": peer[mults].quantile(0.25), "Median": peer[mults].median(),
                          "Mean": peer[mults].mean(), "75th pct": peer[mults].quantile(0.75)}).T
    return df, stats


def implied_prices(target_row, stats):
    """Apply peer 25th-75th percentile multiples to the target's own metrics -> price per share range."""
    t = target_row
    out = {}
    for m, metric, is_ev in [("EV/Revenue", t["_rev"], True), ("EV/EBITDA", t["_ebitda"], True), ("P/E", t["_ni"], False)]:
        vals = []
        for q in ["25th pct", "Median", "75th pct"]:
            v = stats.loc[q, m] * metric
            eq = v - t["_net_debt"] if is_ev else v
            vals.append(eq / t["_shares"])
        out[m] = vals
    return pd.DataFrame(out, index=["Low (25th)", "Mid (median)", "High (75th)"]).T
