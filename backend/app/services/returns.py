"""Historical total return calculations.

METHODOLOGY: for an N-month return, we take the most recent available price
and the closest available trading-day price to (today - N months). Returns use
yfinance's auto-adjusted close, which builds in dividend reinvestment - so
these are total returns, not price-only returns.

LIMITATION: if a fund's price history doesn't reach back N months (e.g. a
fund inception is more recent), that period is returned as null rather than
guessed at.
"""
from datetime import datetime, timedelta

from .. import config


def _closest_price_on_or_before(history: list, target_date: datetime):
    target_str = target_date.strftime("%Y-%m-%d")
    candidates = [p for p in history if p["date"] <= target_str]
    if not candidates:
        return None
    return candidates[-1]  # history is ascending by date


def total_return_for_period(history: list, months: int) -> float:
    if not history:
        return None
    latest = history[-1]
    latest_date = datetime.strptime(latest["date"], "%Y-%m-%d")
    target_date = latest_date - timedelta(days=int(months * 30.44))

    start_point = _closest_price_on_or_before(history, target_date)
    if start_point is None or start_point["close"] in (None, 0):
        return None

    return (latest["close"] - start_point["close"]) / start_point["close"]


def returns_table(history: list) -> dict:
    """Returns {period_months: return_fraction_or_None} for all configured periods."""
    return {
        months: total_return_for_period(history, months)
        for months in config.RETURN_PERIODS_MONTHS
    }


def daily_returns(history: list) -> dict:
    """Return {date: daily_pct_change} for correlation/volatility calcs."""
    out = {}
    for prev, cur in zip(history, history[1:]):
        if prev["close"] and cur["close"]:
            out[cur["date"]] = (cur["close"] - prev["close"]) / prev["close"]
    return out


def blended_portfolio_returns(fund_histories: dict, fund_weights: dict) -> dict:
    """Weighted daily return series for the whole portfolio, aligned by date.

    fund_histories: {ticker: list[PricePoint]}
    fund_weights: {ticker: portfolio_weight}
    NOTE: assumes static weights (no rebalancing) over the lookback window -
    a simplification, since real weights drift with relative performance.
    """
    per_fund_daily = {t: daily_returns(h) for t, h in fund_histories.items()}
    all_dates = set()
    for series in per_fund_daily.values():
        all_dates |= set(series.keys())

    blended = {}
    for date in sorted(all_dates):
        total_w = 0.0
        acc = 0.0
        for t, w in fund_weights.items():
            r = per_fund_daily.get(t, {}).get(date)
            if r is not None:
                acc += w * r
                total_w += w
        if total_w > 0:
            blended[date] = acc / total_w  # renormalize if a fund is missing that date
    return blended
