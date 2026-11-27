# DCF + Trading Comps Engine with Equity Research Note (SEC EDGAR + live market data)

Values any US-listed company two ways from primary sources in one command: a discounted cash flow model built from the company's own 10-K data, and a trading comps analysis across a peer set. It then writes a 2-page equity research note with a rating and price target.

## Why it matters
DCF and comps are the two core valuation methods in investment banking and equity research. Most student models hard-code numbers copied from a website. This engine pulls the financials straight from the SEC's XBRL API, estimates beta and WACC from market data, and shows how sensitive the answer is to its assumptions. It is the same workflow an analyst uses to build a football field for a pitch book or an initiation report.

## Key results: The Home Depot (HD), run on 2026-11-27
Prices, rates and beta are live, so the numbers change every run.

- **Market inputs:** price $362.15, 10-year Treasury 4.91%, raw beta 0.89 (adjusted 0.92), cost of equity 9.53%, after-tax cost of debt 3.74%, **WACC 8.76%**.
- **DCF:** enterprise value $266.9bn, equity value $212.6bn, **$213.01 per share (−41.2% vs price)**. Terminal value is 73% of EV, and the implied exit multiple is 10.5x EBITDA. Revenue growth starts at 1.5% and fades to 2.5%. EBIT margin is 13.5%.
- **Sensitivity:** across WACC 7.8–9.8% and terminal growth 1.5–3.5%, the DCF ranges from $156 to $323 per share. Every cell is below the current price.
- **Comps (LOW, TSCO, WSM, FND):** HD trades at 17.0x EV/EBITDA against a peer median of 12.6x. Applying peer multiples gives $228 (EV/Revenue median), $254 (EV/EBITDA median) and $304 (P/E median) per share.
- **Research note:** blended target = 50% DCF + 50% peer-median EV/EBITDA = **$234, a SELL (−35%)** under the note's mechanical rating rule.
- **Reading the result:** with ~5% risk-free rates and growth based on trailing history, the market price implies a recovery in growth and margins that HD's recent 10-Ks don't show yet. The sensitivity table shows what WACC and growth would be needed to justify the price.

![HD valuation football field](output/HD_football_field.png)

Other outputs: [`output/HD_valuation.xlsx`](output/HD_valuation.xlsx) (summary, 5 years of SEC history, assumptions, projection, WACC × g sensitivity, comps, implied prices) and [`output/HD_equity_research.pdf`](output/HD_equity_research.pdf).

## Methodology
| Step | Source / method |
|---|---|
| Financials (revenue, EBIT, D&A, capex, taxes, debt, cash, working capital) | [SEC XBRL `companyfacts` API](https://www.sec.gov/edgar/sec-api-documentation). Each line item tries an ordered list of US-GAAP tags. Annual 10-K periods only; restatements resolved by the latest filing |
| Price, shares, 52-week range, peer data | Yahoo Finance via `yfinance` |
| Risk-free rate | 10-year Treasury yield, [FRED DGS10](https://fred.stlouisfed.org/series/DGS10) |
| Beta | OLS regression of 5 years of monthly returns against SPY, Blume-adjusted (0.67 × raw + 0.33) |
| Cost of equity | CAPM: rf + β × 5.0% equity risk premium |
| Cost of debt | Interest expense / average debt, bounded to [rf, rf + 4%], after tax |
| Projection | 5 years. Revenue growth starts at the 3-year CAGR and fades linearly to terminal growth. Margins, D&A and capex at 3-year averages; ΔNWC from NWC as a % of revenue |
| Terminal value | Gordon growth (2.5% default), mid-year discounting. Implied exit EV/EBITDA reported as a sanity check |
| Comps | EV/Revenue, EV/EBITDA and P/E on the last fiscal year. Peer 25th / median / 75th percentiles applied to the target |
| Rating (pitch.py) | Target = 50% DCF + 50% peer-median EV/EBITDA value. Upside > +15% Buy, < −15% Sell, otherwise Hold |

## Project structure
```
run.py                  valuation for any ticker + peers; writes Excel and football field
pitch.py                2-page equity research note (PDF) built from run.py's workbook
valuation/sec.py        SEC EDGAR XBRL client and tag mapping
valuation/market.py     prices, beta regression, Treasury yield
valuation/dcf.py        WACC, projection, terminal value, sensitivity
valuation/comps.py      peer multiples and implied prices
tests/test_valuation.py 5 tests
```

## How to run
```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python run.py --ticker HD --peers LOW TSCO WSM FND
python pitch.py --ticker HD     # writes output/HD_equity_research.pdf
pytest -q                       # 5 tests
```

## Tech stack
Python 3.11+, pandas, NumPy, requests (SEC EDGAR and FRED), yfinance, matplotlib, openpyxl, ReportLab (PDF).

## Limitations and next steps
- The projection extrapolates history (3-year averages). It doesn't model management guidance, consensus estimates, or company-specific drivers such as store count or comparable-store sales.
- The 5% equity risk premium and 2.5% terminal growth are fixed defaults. Beta comes from one regression against SPY.
- XBRL tag coverage varies by company, so some tickers may need extra tag fallbacks.
- Next steps: consensus estimates as a second case, precedent transactions, and an LTM (trailing) basis for comps.

This is an educational model, not investment advice.
