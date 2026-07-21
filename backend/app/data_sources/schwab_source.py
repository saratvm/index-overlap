"""Stub for the Schwab (or another brokerage) API.

To activate:
  1. Register an app at https://developer.schwab.com and complete the OAuth
     flow to get an API key/secret and refresh token.
  2. Set SCHWAB_API_KEY / SCHWAB_API_SECRET (env vars or in config.py).
  3. Implement the methods below against Schwab's market-data + accounts
     endpoints, matching the return shapes defined in base.FundDataSource.
  4. Set DATA_SOURCE=schwab (env var or in config.py).

No changes are needed anywhere else in the app - services/routes only depend
on the FundDataSource interface.
"""
from .base import FundDataSource


class SchwabSource(FundDataSource):
    def __init__(self, api_key: str, api_secret: str):
        if not api_key or not api_secret:
            raise ValueError(
                "SCHWAB_API_KEY / SCHWAB_API_SECRET are not set. "
                "Set DATA_SOURCE=yfinance or provide Schwab credentials."
            )
        self.api_key = api_key
        self.api_secret = api_secret

    def get_fund_profile(self, ticker: str) -> dict:
        raise NotImplementedError("Implement against Schwab's instrument/quote endpoint")

    def get_top_holdings(self, ticker: str) -> list:
        raise NotImplementedError("Schwab's public API does not expose fund holdings directly; "
                                   "may require a fund-data add-on or third-party feed")

    def get_sector_weightings(self, ticker: str) -> dict:
        raise NotImplementedError("Implement against Schwab's fundamentals endpoint")

    def get_geography_breakdown(self, ticker: str) -> dict:
        raise NotImplementedError("Implement against Schwab's fundamentals endpoint")

    def get_price_history(self, ticker: str, lookback_days: int) -> list:
        raise NotImplementedError("Implement against Schwab's price history endpoint")
