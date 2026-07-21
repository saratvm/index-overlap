"""Abstract interface every data source must implement.

Any brokerage/data provider (yfinance today, Schwab later) plugs in here.
Services and routes only ever call methods on this interface, never on a
specific provider, so swapping providers is a config change (see config.py),
not a rewrite.
"""
from abc import ABC, abstractmethod
from typing import Optional, TypedDict


class Holding(TypedDict):
    symbol: str
    name: str
    weight: float  # fraction of fund, e.g. 0.075 = 7.5%


class FundProfile(TypedDict):
    ticker: str
    name: str
    category: str
    family: str
    expense_ratio: Optional[float]  # already in percent units, e.g. 0.03 means 0.03%
    total_assets: Optional[float]


class PricePoint(TypedDict):
    date: str  # ISO date
    close: float


class FundDataSource(ABC):
    """Contract for fetching everything the app needs about a fund/ticker."""

    @abstractmethod
    def get_fund_profile(self, ticker: str) -> FundProfile:
        ...

    @abstractmethod
    def get_top_holdings(self, ticker: str) -> list:
        """Return list[Holding] for disclosed top holdings (weights sum to <=1.0)."""

    @abstractmethod
    def get_sector_weightings(self, ticker: str) -> dict:
        """Return dict[sector_name, weight_fraction]."""

    @abstractmethod
    def get_geography_breakdown(self, ticker: str) -> dict:
        """Return dict[country_name, weight_fraction], normalized to sum to 1.0."""

    @abstractmethod
    def get_price_history(self, ticker: str, lookback_days: int) -> list:
        """Return list[PricePoint] ascending by date, daily granularity."""
