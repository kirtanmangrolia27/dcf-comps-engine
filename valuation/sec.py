"""Pull annual financials straight from SEC EDGAR XBRL 'company facts' (free, no key).

Companies tag the same line item differently, so each field has an ordered list of
candidate US-GAAP tags; the first tag with data for a given fiscal year wins.
"""
import json
import time
from pathlib import Path

import pandas as pd
import requests

UA = {"User-Agent": "dcf-comps-student-project contact@example.org"}
CACHE = Path(__file__).resolve().parent.parent / "data"
CACHE.mkdir(exist_ok=True)

FLOW_TAGS = {
    "revenue": ["Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
                "RevenueFromContractWithCustomerIncludingAssessedTax", "SalesRevenueNet"],
    "operating_income": ["OperatingIncomeLoss"],
    "pretax_income": ["IncomeLossFromContinuingOperationsBeforeIncomeTaxesExtraordinaryItemsNoncontrollingInterest",
                      "IncomeLossFromContinuingOperationsBeforeIncomeTaxesMinorityInterestAndIncomeLossFromEquityMethodInvestments"],
    "income_tax": ["IncomeTaxExpenseBenefit"],
    "net_income": ["NetIncomeLoss"],
    "d_and_a": ["DepreciationDepletionAndAmortization", "DepreciationAmortizationAndAccretionNet",
                "DepreciationAndAmortization", "Depreciation"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment", "PaymentsToAcquireProductiveAssets"],
    "interest_expense": ["InterestExpense", "InterestExpenseNonoperating", "InterestExpenseDebt", "InterestPaidNet"],
    "diluted_shares": ["WeightedAverageNumberOfDilutedSharesOutstanding"],
    "eps_diluted": ["EarningsPerShareDiluted"],
}
STOCK_TAGS = {
    "cash": ["CashAndCashEquivalentsAtCarryingValue", "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents"],
    "short_investments": ["ShortTermInvestments", "MarketableSecuritiesCurrent", "AvailableForSaleSecuritiesDebtSecuritiesCurrent"],
    "current_assets": ["AssetsCurrent"],
    "current_liabilities": ["LiabilitiesCurrent"],
    "debt_current": ["LongTermDebtCurrent", "DebtCurrent", "LongTermDebtAndCapitalLeaseObligationsCurrent"],
    "debt_noncurrent": ["LongTermDebtNoncurrent", "LongTermDebtAndCapitalLeaseObligations"],
    "commercial_paper": ["CommercialPaper", "ShortTermBorrowings"],
}


def _get(url):
    r = requests.get(url, headers=UA, timeout=30)
    r.raise_for_status()
    time.sleep(0.15)  # stay well under SEC's 10 requests/second limit
    return r.json()


def cik_for(ticker: str) -> str:
    path = CACHE / "company_tickers.json"
    if not path.exists():
        path.write_text(json.dumps(_get("https://www.sec.gov/files/company_tickers.json")))
    for row in json.loads(path.read_text()).values():
        if row["ticker"].upper() == ticker.upper():
            return f"{int(row['cik_str']):010d}"
    raise KeyError(f"{ticker} not found in SEC ticker list")


def company_facts(ticker: str, refresh=False) -> dict:
    path = CACHE / f"facts_{ticker.upper()}.json"
    if refresh or not path.exists():
        path.write_text(json.dumps(_get(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik_for(ticker)}.json")))
    return json.loads(path.read_text())


def _series(facts, tags, duration: bool) -> pd.Series:
    """Annual values keyed by fiscal-period end date; first matching tag per year wins."""
    out = {}
    gaap = facts["facts"].get("us-gaap", {})
    for tag in tags:
        if tag not in gaap:
            continue
        units = gaap[tag]["units"]
        rows = units.get("USD") or units.get("shares") or units.get("USD/shares") or []
        for r in rows:
            if r.get("form") not in ("10-K", "10-K/A"):
                continue
            end = pd.Timestamp(r["end"])
            if duration:
                if "start" not in r:
                    continue
                days = (end - pd.Timestamp(r["start"])).days
                if not 350 <= days <= 380:
                    continue
            key = end
            # later filings restate earlier years; keep the most recent filing per period
            if key not in out or (out[key][0] == tag and r["filed"] > out[key][2]):
                if key not in out or out[key][0] == tag:
                    out[key] = (tag, r["val"], r["filed"])
    s = pd.Series({k: v[1] for k, v in out.items()}, dtype=float).sort_index()
    return s


def annual_financials(ticker: str, years: int = 5) -> pd.DataFrame:
    facts = company_facts(ticker)
    cols = {}
    for k, tags in FLOW_TAGS.items():
        cols[k] = _series(facts, tags, duration=True)
    for k, tags in STOCK_TAGS.items():
        cols[k] = _series(facts, tags, duration=False)
    df = pd.DataFrame(cols)
    rev_ends = cols["revenue"].index
    df = df.loc[df.index.isin(rev_ends)].sort_index().tail(years)
    df = df.fillna({"short_investments": 0, "debt_current": 0, "commercial_paper": 0, "interest_expense": 0})
    df["total_debt"] = df["debt_current"] + df["debt_noncurrent"].fillna(0) + df["commercial_paper"]
    df["ebitda"] = df["operating_income"] + df["d_and_a"]
    df["nwc"] = (df["current_assets"] - df["cash"] - df["short_investments"]) - (df["current_liabilities"] - df["debt_current"] - df["commercial_paper"])
    df.index = [d.strftime("FY%Y-%m") for d in df.index]
    df.attrs["name"] = facts.get("entityName", ticker)
    return df
