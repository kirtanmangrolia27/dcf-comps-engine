# DCF + Comps – one-page study guide

**Two ways to value a company.** *Intrinsic* (DCF): what the cash flows are worth. *Relative* (comps): what similar companies trade at. Bankers show both on a **football field**.

**DCF in five steps (interview answer)**
1. Project **unlevered free cash flow** = EBIT × (1 − tax) + D&A − capex − increase in NWC. Unlevered = before interest, so it belongs to debt *and* equity holders.
2. Discount at **WACC** = E/(D+E)·Ke + D/(D+E)·Kd·(1 − t). Ke from CAPM: rf + β × ERP.
3. **Terminal value** (usually 60–80% of EV): Gordon growth FCF₅ × (1+g)/(WACC − g), or an exit multiple × final EBITDA.
4. Sum PVs → **enterprise value**. Subtract net debt → **equity value**. Divide by diluted shares → **price per share**.
5. **Sensitize** WACC and g, because small changes move the answer a lot.

**Comps in four steps**
1. Pick peers (same industry, size, growth, margins). 2. Compute EV/Revenue, EV/EBITDA, P/E. 3. Take the 25th–75th percentile range. 4. Apply to the target's metric; for EV multiples subtract net debt before dividing by shares.

**Key pairings (very common question):** EV multiples use metrics available to all capital providers (Revenue, EBITDA, EBIT). Equity multiples use metrics after interest (net income → P/E). Never mix them.

**What this project taught (talking points)**
- Real data is messy: companies use different XBRL tags for the same line (e.g. revenue has 4+ tags), fiscal years end in different months, and later filings restate earlier years.
- Beta was estimated myself (regression vs SPY), not copied from a website; Blume adjustment pulls it toward 1.
- For Home Depot the DCF came out well below the market price. Reasons: risk-free near 5%, trailing growth only ~1.5%. The market is pricing in faster growth, so the useful question is "what growth and WACC justify today's price?", which the sensitivity table answers.

**Likely questions**
- *Why mid-year convention?* Cash arrives through the year, not all on Dec 31, so discount each year by t − 0.5.
- *Why can a DCF disagree with the market?* Assumptions (growth, margins, WACC, terminal) differ from what investors expect.
- *Gordon vs exit multiple?* Gordon ties value to fundamentals; exit multiple ties it to the market. Check each against the other (this model reports the implied exit multiple).
- *If WACC goes up 1%?* Value falls, mostly through the terminal value.

**Limitations.** Last fiscal year, not LTM; leases and minority interest not adjusted; single-stage fade; peers chosen by hand.
