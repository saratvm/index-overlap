from typing import Optional

from pydantic import BaseModel


class FundEntry(BaseModel):
    ticker: str
    weight_pct: float  # as entered by the user, e.g. 25.0 means 25.0%


class PortfolioPayload(BaseModel):
    funds: list


class AITickersPayload(BaseModel):
    tickers: list


class StressTestParams(BaseModel):
    drop_pct: float = 0.20
    mode: str = "tech"  # "tech" | "ai"
