"""Turn the valuation outputs into a 2-page equity research note (PDF).
Run `python run.py --ticker HD ...` first, then `python pitch.py --ticker HD`.
Rating rule (mechanical, stated in the note): blended target = 50% DCF + 50% peer-median EV/EBITDA value;
upside > +15% Buy, < -15% Sell, otherwise Hold."""
import argparse
from datetime import date

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

p = argparse.ArgumentParser(); p.add_argument("--ticker", default="HD"); a = p.parse_args()
T = a.ticker.upper()
x = pd.ExcelFile(f"output/{T}_valuation.xlsx")
S = pd.read_excel(x, "Summary", index_col=0)["Value"]
H = pd.read_excel(x, "SEC history ($mm)", index_col=0)
comps = pd.read_excel(x, "Comps", index_col=0)
imp = pd.read_excel(x, "Implied price", index_col=0)
sens = pd.read_excel(x, "DCF sensitivity ($-sh)", index_col=0)

price, dcf = float(S["Price"]), float(S["DCF Value per share"])
comp_mid = float(imp.loc["EV/EBITDA", "Mid (median)"])
target = 0.5 * dcf + 0.5 * comp_mid
up = target / price - 1
rating = "BUY" if up > 0.15 else "SELL" if up < -0.15 else "HOLD"
rev, ebit, ni = H.loc["revenue"], H.loc["operating_income"], H.loc["net_income"]
fcf = H.loc["operating_income"] * (1 - 0.24) + H.loc["d_and_a"] - H.loc["capex"]
g3 = (rev.iloc[-1] / rev.iloc[-4]) ** (1 / 3) - 1
m_first, m_last = ebit.iloc[0] / rev.iloc[0], ebit.iloc[-1] / rev.iloc[-1]
peer_med = comps.drop(index=T)["EV/EBITDA"].median()

st = {k: ParagraphStyle(k, fontName=f, fontSize=s, leading=s * 1.3, spaceAfter=sa, textColor=c)
      for k, f, s, sa, c in [("h", "Helvetica-Bold", 16, 4, colors.HexColor("#1F3864")), ("s", "Helvetica-Bold", 11, 3, colors.HexColor("#1F3864")),
                              ("b", "Helvetica", 9.5, 5, colors.black), ("n", "Helvetica-Oblique", 7.5, 2, colors.grey)]}
el = [Paragraph(f"{S['Company']} ({T}) | Equity Research Note", st["h"]),
      Paragraph(f"{date.today():%B %d, %Y} | Kirtan Mangrolia | Rating: <b>{rating}</b> | Price ${price:,.2f} | "
                f"12-month target ${target:,.0f} ({up:+.0%})", st["b"]),
      Paragraph("Investment summary", st["s"])]
bullets = [
    f"<b>Premium multiple, slowing fundamentals.</b> {T} trades at {comps.loc[T, 'EV/EBITDA']:.1f}x EV/EBITDA vs a peer median of {peer_med:.1f}x, "
    f"while revenue grew only {g3:.1%} a year over the last three fiscal years and operating margin moved from {m_first:.1%} to {m_last:.1%}.",
    f"<b>Intrinsic value below the market.</b> A DCF (WACC {S['wacc']:.1%}, 2.5% terminal growth, 10-year Treasury {S['Risk-free (10y UST)']:.2%}) gives ${dcf:,.0f}/share; "
    f"terminal value is {S['DCF TV % of EV']:.0%} of EV, implying {S['DCF Implied exit EV/EBITDA']:.1f}x exit EBITDA.",
    f"<b>Relative value.</b> At the peer median EV/EBITDA the stock is worth ${comp_mid:,.0f}; peer P/E implies ${imp.loc['P/E','Low (25th)']:,.0f}–${imp.loc['P/E','High (75th)']:,.0f}.",
    (f"<b>What would change the view.</b> Even the most generous DCF case in the sensitivity grid (WACC {sens.index[0]}, terminal growth {sens.columns[-1]}) "
     f"gives ${sens.values.max():,.0f}, {'below' if sens.values.max() < price else 'above'} today's price, so the market is pricing faster growth than the 10-K history shows."),
]
el += [Paragraph("• " + b, st["b"]) for b in bullets]
el.append(Paragraph("Financial summary ($mm, fiscal years from 10-K filings)", st["s"]))
rows = [["", *[c.replace("FY", "") for c in H.columns]]]
for lab, s in [("Revenue", rev), ("Operating income", ebit), ("Operating margin", ebit / rev), ("Net income", ni), ("Approx. unlevered FCF", fcf)]:
    rows.append([lab, *[f"{v:.1%}" if "margin" in lab else f"{v:,.0f}" for v in s]])
t = Table(rows, hAlign="LEFT")
t.setStyle(TableStyle([("FONT", (0, 0), (-1, -1), "Helvetica", 8.5), ("FONT", (0, 0), (-1, 0), "Helvetica-Bold", 8.5),
                       ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9E1F2")), ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
                       ("LINEBELOW", (0, 0), (-1, 0), 0.5, colors.grey)]))
el += [t, Spacer(1, 6), Paragraph("Valuation", st["s"]), Image(f"output/{T}_football_field.png", width=6.4 * inch, height=3.04 * inch)]
el += [Paragraph("Key risks to the view", st["s"])] + [Paragraph("• " + r, st["b"]) for r in [
    "Upside: a housing turnover recovery or rate cuts lift comparable sales and margins faster than the trailing data implies.",
    "Upside: the market keeps paying a quality premium for scale, returns on capital and buybacks.",
    "Model risk: growth and margins are anchored to the last three years; the DCF is very sensitive to WACC and terminal growth."]]
el.append(Paragraph("Method: data pulled from SEC EDGAR XBRL, FRED and Yahoo Finance by the open-source engine in this repo; beta estimated by regression vs SPY. "
                    "Rating is mechanical (see pitch.py). Student project, not investment advice.", st["n"]))
SimpleDocTemplate(f"output/{T}_equity_research.pdf", pagesize=letter, leftMargin=0.7 * inch, rightMargin=0.7 * inch,
                  topMargin=0.6 * inch, bottomMargin=0.6 * inch).build(el)
print(f"{T}: {rating}, target ${target:,.0f} ({up:+.0%}) -> output/{T}_equity_research.pdf")
