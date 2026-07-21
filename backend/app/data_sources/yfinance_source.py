"""Free, no-key data source backed by yfinance (Yahoo Finance).

KNOWN LIMITATIONS (see README for full details):
- yfinance only exposes each ETF's *top* disclosed holdings (typically 10-25
  names), not the complete underlying holdings list. Overlap and concentration
  calculations are therefore based on disclosed holdings only and are labeled
  "approximate" throughout the UI.
- yfinance does not expose a fund-level country/geography breakdown directly.
  We derive one by looking up the home country of each disclosed top holding
  and re-weighting to 100% across those disclosed names. This assumes the
  undisclosed remainder of the fund has a similar country mix to its top
  holdings, which is a reasonable but unverified approximation.
"""
import math
import time
from datetime import datetime, timedelta, timezone

import yfinance as yf

from .. import config
from ..cache import get_or_fetch, peek
from .base import FundDataSource


def _with_retry(fetch_fn, attempts=3, base_delay=1.5):
    """Yahoo Finance intermittently times out, especially under concurrency.
    Retry a few times with backoff before giving up."""
    last_exc = None
    for i in range(attempts):
        try:
            return fetch_fn()
        except Exception as e:
            last_exc = e
            if i < attempts - 1:
                time.sleep(base_delay * (2 ** i))
    raise last_exc


def _safe_float(value):
    if value is None:
        return None
    try:
        f = float(value)
        if math.isnan(f):
            return None
        return f
    except (TypeError, ValueError):
        return None


class YFinanceSource(FundDataSource):
    def get_fund_profile(self, ticker: str) -> dict:
        def fetch():
            info = yf.Ticker(ticker).info
            overview = {}
            try:
                overview = yf.Ticker(ticker).funds_data.fund_overview or {}
            except Exception:
                pass
            return {
                "ticker": ticker,
                "name": info.get("longName") or info.get("shortName") or ticker,
                "category": info.get("category") or overview.get("categoryName") or "Unknown",
                "family": info.get("fundFamily") or overview.get("family") or "Unknown",
                "expense_ratio": _safe_float(info.get("netExpenseRatio")),
                "total_assets": _safe_float(info.get("totalAssets")),
            }

        key = f"profile_{ticker}"
        try:
            return get_or_fetch(key, config.TTL_PROFILE, lambda: _with_retry(fetch))
        except Exception:
            stale = peek(key)
            if stale is not None:
                return stale
            raise

    def get_top_holdings(self, ticker: str) -> list:
        def fetch():
            fd = yf.Ticker(ticker).funds_data
            df = fd.top_holdings
            if df is None or df.empty:
                return []
            out = []
            for symbol, row in df.iterrows():
                out.append({
                    "symbol": symbol,
                    "name": row.get("Name", symbol),
                    "weight": _safe_float(row.get("Holding Percent")) or 0.0,
                })
            return out

        key = f"holdings_{ticker}"
        try:
            return get_or_fetch(key, config.TTL_HOLDINGS, lambda: _with_retry(fetch))
        except Exception:
            stale = peek(key)
            if stale is not None:
                return stale
            raise

    def get_sector_weightings(self, ticker: str) -> dict:
        def fetch():
            fd = yf.Ticker(ticker).funds_data
            weights = fd.sector_weightings or {}
            return {k: _safe_float(v) or 0.0 for k, v in weights.items()}

        key = f"sectors_{ticker}"
        try:
            return get_or_fetch(key, config.TTL_HOLDINGS, lambda: _with_retry(fetch))
        except Exception:
            stale = peek(key)
            if stale is not None:
                return stale
            raise

    def _company_country(self, symbol: str) -> str:
        def fetch():
            info = yf.Ticker(symbol).info
            return info.get("country") or "Unknown"

        key = f"country_{symbol}"
        try:
            return get_or_fetch(key, config.TTL_COMPANY_COUNTRY, lambda: _with_retry(fetch))
        except Exception:
            # Don't cache a transient failure for 30 days - just fall back for this call.
            stale = peek(key)
            return stale if stale is not None else "Unknown"

    def get_geography_breakdown(self, ticker: str) -> dict:
        holdings = self.get_top_holdings(ticker)
        if not holdings:
            return {}

        country_weight: dict = {}
        disclosed_total = 0.0
        for h in holdings:
            country = self._company_country(h["symbol"])
            w = h["weight"]
            country_weight[country] = country_weight.get(country, 0.0) + w
            disclosed_total += w

        if disclosed_total <= 0:
            return {}

        # Re-weight disclosed country mix to sum to 1.0 (see module docstring
        # for the assumption this relies on).
        return {c: w / disclosed_total for c, w in country_weight.items()}

    def get_price_history(self, ticker: str, lookback_days: int) -> list:
        def fetch():
            end = datetime.now(timezone.utc)
            start = end - timedelta(days=lookback_days + 10)
            hist = yf.Ticker(ticker).history(
                start=start.strftime("%Y-%m-%d"),
                end=end.strftime("%Y-%m-%d"),
                interval="1d",
                auto_adjust=True,
            )
            if hist is None or hist.empty:
                return []
            out = []
            for idx, row in hist.iterrows():
                out.append({
                    "date": idx.strftime("%Y-%m-%d"),
                    "close": _safe_float(row.get("Close")),
                })
            return [p for p in out if p["close"] is not None]

        key = f"price_{ticker}_{lookback_days}"
        try:
            return get_or_fetch(key, config.TTL_PRICE_HISTORY, lambda: _with_retry(fetch))
        except Exception:
            stale = peek(key)
            if stale is not None:
                return stale
            raise
