"""Diversification recommendation engine.

METHODOLOGY (shown in UI, stated explicitly per the app's requirements):
Candidates are ranked by, in order:
  1. Lowest trailing-12-month daily-return correlation to your current
     blended portfolio (a Pearson correlation coefficient, -1 to 1). Lower
     (more negative or closer to 0) correlation means the candidate tends to
     move more independently of your current holdings - a better
     diversifier by definition.
  2. Tiebreaker: highest 3-year risk-adjusted return, computed as
     (36-month total return) / (annualized daily-return volatility). This is
     a simple return-per-unit-of-risk proxy, NOT a true Sharpe ratio - it
     does not subtract a risk-free rate.

LIMITATION: correlation and volatility are both computed only over the
lookback window available in price history (up to ~3 years via yfinance daily
data), and both are backward-looking - they describe how a fund has behaved
historically, not how it will behave going forward.
"""
import math

from . import returns as returns_svc


def pearson_correlation(series_a: dict, series_b: dict) -> float:
    common_dates = sorted(set(series_a.keys()) & set(series_b.keys()))
    if len(common_dates) < 20:
        return None  # not enough overlapping history to trust a correlation

    a = [series_a[d] for d in common_dates]
    b = [series_b[d] for d in common_dates]
    n = len(a)
    mean_a = sum(a) / n
    mean_b = sum(b) / n
    cov = sum((a[i] - mean_a) * (b[i] - mean_b) for i in range(n))
    var_a = sum((x - mean_a) ** 2 for x in a)
    var_b = sum((x - mean_b) ** 2 for x in b)
    denom = math.sqrt(var_a * var_b)
    if denom == 0:
        return None
    return cov / denom


def annualized_volatility(daily_return_series: dict) -> float:
    values = list(daily_return_series.values())
    if len(values) < 20:
        return None
    n = len(values)
    mean = sum(values) / n
    variance = sum((v - mean) ** 2 for v in values) / n
    daily_std = math.sqrt(variance)
    return daily_std * math.sqrt(252)


def risk_adjusted_return(history: list) -> float:
    total_return_36mo = returns_svc.total_return_for_period(history, 36)
    if total_return_36mo is None:
        return None
    vol = annualized_volatility(returns_svc.daily_returns(history))
    if not vol:
        return None
    return total_return_36mo / vol


def rank_candidates(candidate_data: dict, portfolio_daily_returns: dict) -> list:
    """candidate_data: {ticker: {"history": [...], "profile": {...}, "category": str}}"""
    ranked = []
    for ticker, data in candidate_data.items():
        history = data["history"]
        daily = returns_svc.daily_returns(history)
        correlation = pearson_correlation(daily, portfolio_daily_returns)
        radr = risk_adjusted_return(history)
        ranked.append({
            "ticker": ticker,
            "category": data["category"],
            "profile": data["profile"],
            "returns": returns_svc.returns_table(history),
            "correlation_to_portfolio": correlation,
            "risk_adjusted_return_3y": radr,
        })

    def sort_key(item):
        corr = item["correlation_to_portfolio"]
        radr = item["risk_adjusted_return_3y"]
        # Missing correlation sorts last; missing RADR sorts last within ties.
        corr_key = corr if corr is not None else 1.0
        radr_key = -(radr if radr is not None else -999)
        return (corr_key, radr_key)

    return sorted(ranked, key=sort_key)
