# DCF + Trading Comps Engine (SEC EDGAR + live market data)

Values any US-listed company two ways, from primary sources, in one command:
- **DCF** built from the company's own 10-K data pulled from the SEC EDGAR XBRL API.
- **Trading comps** across a peer set, with implied share-price ranges and a football field chart.

```bash
pip install -r requirements.txt
python run.py --ticker HD --peers LOW TSCO WSM FND
pytest -q   # 5 tests
```
Outputs `output/<TICKER>_valuation.xlsx` (summary, 5 years of SEC history, assumptions, projection, WACC × g sensitivity, comps, implied prices) and `output/<TICKER>_football_field.png`.

## How it works
| Step | Source / method |
|---|---|
| Financials (revenue, EBIT, D&A, capex, taxes, debt, cash, working capital) | SEC `companyfacts` XBRL API; ordered fallback lists of US-GAAP tags per line item; annual 10-K periods only; restatements resolved by latest filing |
| Price, shares, 52-week range | Yahoo Finance |
| Risk-free rate | 10-year Treasury yield from FRED |
| Beta | Own OLS regression of 5 years of monthly returns vs SPY, Blume-adjusted (0.67·raw + 0.33) |
| Cost of equity | CAPM: rf + β × 5.0% ERP |
| Cost of debt | Interest expense / average debt, bounded to [rf, rf+4%], tax-effected |
| Projection | 5 years; revenue growth starts at the 3-yr CAGR and fades linearly to terminal growth; margins, D&A, capex at 3-yr averages; ΔNWC from NWC % of revenue |
| Terminal value | Gordon growth (2.5% default) with mid-year discounting; implied exit EV/EBITDA reported as a sanity check |
| Comps | EV/Revenue, EV/EBITDA, P/E on last fiscal year; peers' 25th / median / 75th percentiles applied to the target |

## Example output: Home Depot (run 2026-11-19)
- Market: price $336.68, 10y UST 5.07%, adjusted beta 0.93 → WACC 8.9%.
- DCF: $207/share (EV $261bn; terminal value 73% of EV; implied exit 10.3x EBITDA).
- Comps (LOW, TSCO, WSM, FND): median EV/EBITDA 12.1x → $240/share; P/E range $262–$331.
- HD trades at a premium to peers (16.0x EBITDA vs 12.1x median). With 5%+ risk-free rates and history-based growth of ~1.5%, the DCF says the market is pricing in a recovery in growth and margins that the trailing numbers don't show yet. That gap is the interesting part, and the sensitivity table shows what WACC and growth would justify the price.

Numbers change every run because price, rates and beta are live. Not investment advice.

## Equity research note
`python pitch.py --ticker HD` turns the valuation into a 2-page research note (`output/HD_equity_research.pdf`): rating, 12-month target (50% DCF + 50% peer-median EV/EBITDA), investment summary written from the numbers, 5-year financial summary from the 10-Ks, football field, and key risks. The rating rule is mechanical and stated in the note. For HD on 2026-11-19: **SELL, target $224 (−34%)**, because even the most generous DCF case ($311) sits below the $337 price.
