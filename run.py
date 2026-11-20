"""DCF + trading comps for any US-listed company, using SEC filings and live market data.

python run.py --ticker HD --peers LOW TSCO WSM FND
"""
import argparse
from dataclasses import asdict
from datetime import date

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import yfinance as yf

from valuation.sec import annual_financials
from valuation.market import price_and_shares, regression_beta, risk_free_10y
from valuation import dcf
from valuation.comps import comps_table, implied_prices

p = argparse.ArgumentParser()
p.add_argument("--ticker", default="HD")
p.add_argument("--peers", nargs="+", default=["LOW", "TSCO", "WSM", "FND"])
p.add_argument("--erp", type=float, default=0.05)
p.add_argument("--g", type=float, default=0.025)
a = p.parse_args()
T = a.ticker.upper()

hist = annual_financials(T)
price, shares = price_and_shares(T)
raw_beta, beta = regression_beta(T)
rf = risk_free_10y()
last = hist.iloc[-1]
debt = last["total_debt"]
net_debt = debt - last["cash"] - last["short_investments"]
mcap = price * shares

asm = dcf.fill_defaults(dcf.DCFAssumptions(risk_free=rf, beta=beta, equity_risk_premium=a.erp, terminal_growth=a.g), hist)
w = dcf.wacc(asm, mcap, debt)
proj = dcf.project(asm, hist)
val = dcf.value(proj, w["wacc"], asm.terminal_growth, net_debt, shares)
sens = dcf.sensitivity(proj, w["wacc"], asm.terminal_growth, net_debt, shares)

table, stats = comps_table(T, a.peers)
implied = implied_prices(table.loc[T], stats)

print(f"{hist.attrs['name']} ({T})  price ${price:,.2f}  as of {date.today()}")
print(f"rf {rf:.2%} | beta raw {raw_beta:.2f} adj {beta:.2f} | Ke {w['cost_of_equity']:.2%} | Kd(after-tax) {w['after_tax_cost_of_debt']:.2%} | WACC {w['wacc']:.2%}")
print(f"Growth Y1 {asm.growth_y1:.1%} fading to {asm.terminal_growth:.1%} | EBIT margin {asm.ebit_margin:.1%} | tax {asm.tax_rate:.1%}")
print(f"DCF: EV ${val['Enterprise value']/1e9:,.1f}bn | equity ${val['Equity value']/1e9:,.1f}bn | ${val['Value per share']:,.2f}/share "
      f"({val['Value per share']/price-1:+.1%} vs price) | TV {val['TV % of EV']:.0%} of EV | implied exit {val['Implied exit EV/EBITDA']:.1f}x")
show = ["Market cap ($bn)", "EV ($bn)", "Revenue growth", "EBITDA margin", "EV/Revenue", "EV/EBITDA", "P/E"]
print("\nComps\n" + table[show].round(2).to_string())
print("\nPeer multiples\n" + stats.round(2).to_string())
print("\nImplied price per share\n" + implied.round(2).to_string())

# ---------- Excel ----------
out = f"output/{T}_valuation.xlsx"
with pd.ExcelWriter(out, engine="openpyxl") as xw:
    summary = pd.Series({"Company": hist.attrs["name"], "Price": price, "Diluted shares (mm)": shares / 1e6,
                         "Market cap ($mm)": mcap / 1e6, "Net debt ($mm)": net_debt / 1e6,
                         **{k: v for k, v in w.items()}, "Risk-free (10y UST)": rf, "Raw beta": raw_beta,
                         "Adjusted beta": beta, **{f"DCF {k}": v for k, v in val.items()}}).to_frame("Value")
    summary.to_excel(xw, sheet_name="Summary")
    (hist / 1e6).T.to_excel(xw, sheet_name="SEC history ($mm)")
    pd.Series(asdict(asm)).to_frame("Assumption").to_excel(xw, sheet_name="DCF assumptions")
    pd.concat([proj.drop(index="Growth") / 1e6, proj.loc[["Growth"]]]).to_excel(xw, sheet_name="DCF projection ($mm)")
    sens.to_excel(xw, sheet_name="DCF sensitivity ($-sh)")
    table.drop(columns=[c for c in table.columns if c.startswith("_")]).to_excel(xw, sheet_name="Comps")
    stats.to_excel(xw, sheet_name="Peer stats")
    implied.to_excel(xw, sheet_name="Implied price")
    for ws in xw.book.worksheets:
        ws.column_dimensions["A"].width = 34
        for col in "BCDEFGHIJKLMN":
            ws.column_dimensions[col].width = 15
        for row in ws.iter_rows(min_row=2):
            for c in row[1:]:
                if isinstance(c.value, float):
                    c.number_format = "0.0%" if abs(c.value) < 1 and c.value != 0 else "#,##0.00"

# ---------- football field ----------
fi = yf.Ticker(T).fast_info
bars = {"52-week range": (fi["year_low"], fi["year_high"]),
        "DCF (WACC ±1%, g ±1%)": (sens.min().min(), sens.max().max())}
for m in implied.index:
    bars[f"Comps {m} (25th–75th)"] = (implied.loc[m].min(), implied.loc[m].max())
fig, ax = plt.subplots(figsize=(8, 3.8))
for i, (k, (lo, hi)) in enumerate(bars.items()):
    ax.barh(i, hi - lo, left=lo, color="#1F3864", height=0.5)
    ax.text(hi, i, f"  ${lo:,.0f}–${hi:,.0f}", va="center", fontsize=8)
ax.axvline(price, color="#C55A11", ls="--", label=f"Current ${price:,.0f}")
ax.set_yticks(range(len(bars)), list(bars)); ax.invert_yaxis(); ax.legend(loc="lower right")
ax.set_title(f"{T} valuation football field ($/share)"); fig.tight_layout()
fig.savefig(f"output/{T}_football_field.png", dpi=150)
print(f"\nWrote {out} and output/{T}_football_field.png")
