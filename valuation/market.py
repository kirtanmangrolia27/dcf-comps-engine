"""Market inputs: share price and shares (Yahoo Finance), beta (own regression), 10y Treasury (FRED)."""
import io
import numpy as np
import pandas as pd
import requests
import yfinance as yf


def price_and_shares(ticker):
    fi = yf.Ticker(ticker).fast_info
    return float(fi["last_price"]), float(fi["shares"])


def regression_beta(ticker, benchmark="SPY", years=5):
    """OLS beta of monthly returns vs the S&P 500 ETF, plus Blume adjustment (0.67*raw + 0.33)."""
    px = yf.download([ticker, benchmark], period=f"{years}y", interval="1mo", auto_adjust=True, progress=False)["Close"]
    r = px.pct_change().dropna()
    cov = np.cov(r[ticker], r[benchmark])
    raw = cov[0, 1] / cov[1, 1]
    return raw, 0.67 * raw + 0.33


def risk_free_10y():
    txt = requests.get("https://fred.stlouisfed.org/graph/fredgraph.csv?id=DGS10", timeout=30).text
    s = pd.read_csv(io.StringIO(txt)).iloc[:, 1]
    s = pd.to_numeric(s, errors="coerce").dropna()
    return float(s.iloc[-1]) / 100
