"""AI/tech/US concentration risk analysis and stress testing.

METHODOLOGY (shown in UI):
- Tech sector exposure = portfolio-weighted average of each fund's *full*
  sector_weightings["technology"] (optionally + "communication_services" if
  you toggle "tech-adjacent" on, since GICS classifies Google/Meta/etc. there
  even though most people think of them as tech). This uses each fund's
  complete sector breakdown, so it's the most reliable of the three exposure
  numbers.
- AI-ticker exposure = portfolio-weighted look-through sum of your holdings'
  weight in a curated, editable list of AI-related tickers (see
  config.get_ai_tickers()). LIMITATION: only covers each fund's disclosed top
  holdings, so this is a floor/lower-bound, not a complete figure - a fund
  could hold additional AI-exposed names outside its disclosed top 10-25.
- US market exposure = portfolio-weighted average of each fund's
  geography_breakdown["United States"], itself derived from the home country
  of disclosed top holdings (see yfinance_source.py) - also an approximation.
- Concentration risk score (0-100) blends the three exposures above with
  average pairwise holdings overlap, using the weights in
  config.RISK_SCORE_WEIGHTS. This is a judgment-call formula, not a standard
  industry metric - weights and inputs are surfaced in the UI.
"""
from .. import config


def tech_exposure(fund_sectors: dict, fund_weights: dict, include_adjacent: bool = False) -> float:
    total = 0.0
    for ticker, weight in fund_weights.items():
        sectors = fund_sectors.get(ticker, {})
        keys = config.TECH_SECTOR_KEYS + (config.TECH_ADJACENT_SECTOR_KEYS if include_adjacent else [])
        fund_tech = sum(sectors.get(k, 0.0) for k in keys)
        total += weight * fund_tech
    return total


def us_exposure(fund_geo: dict, fund_weights: dict) -> float:
    total = 0.0
    for ticker, weight in fund_weights.items():
        geo = fund_geo.get(ticker, {})
        total += weight * geo.get("United States", 0.0)
    return total


def ai_exposure(fund_holdings: dict, fund_weights: dict, ai_tickers: list = None) -> float:
    ai_set = set(ai_tickers or config.get_ai_tickers())
    total = 0.0
    for ticker, weight in fund_weights.items():
        holdings = fund_holdings.get(ticker, [])
        fund_ai = sum(h["weight"] for h in holdings if h["symbol"] in ai_set)
        total += weight * fund_ai
    return total


def average_pairwise_overlap(overlap_matrix: dict) -> float:
    tickers = list(overlap_matrix.keys())
    pairs = []
    for i, a in enumerate(tickers):
        for b in tickers[i + 1:]:
            pairs.append(overlap_matrix[a][b])
    return sum(pairs) / len(pairs) if pairs else 0.0


def concentration_risk_score(tech_exp: float, ai_exp: float, us_exp: float, avg_overlap: float) -> dict:
    weights = config.RISK_SCORE_WEIGHTS
    raw = (
        weights["tech_exposure"] * tech_exp
        + weights["ai_exposure"] * ai_exp
        + weights["us_exposure"] * us_exp
        + weights["avg_overlap"] * avg_overlap
    )
    return {
        "score": round(raw * 100, 1),
        "inputs": {
            "tech_exposure": tech_exp,
            "ai_exposure": ai_exp,
            "us_exposure": us_exp,
            "avg_overlap": avg_overlap,
        },
        "weights": weights,
    }


def stress_test(exposed_fraction_by_fund: dict, fund_weights: dict,
                 drop_pct: float, mode: str = "tech") -> dict:
    """Model an isolated shock to each fund's AI/tech-exposed segment only.

    SIMPLIFICATION: this treats the non-tech/non-AI remainder of each fund as
    unaffected by the shock (impact = -drop_pct * that fund's tech-or-AI
    weight). Real market stress events are correlated across sectors to some
    degree, so this understates total portfolio impact - it isolates the
    AI/tech-specific component of a hypothetical drawdown, not a full-market
    crash scenario.

    exposed_fraction_by_fund: {ticker: fraction} - the caller resolves whether
    this is tech-sector fraction or AI-ticker fraction based on `mode`.
    """
    per_fund_impact = {}
    portfolio_impact = 0.0
    for ticker, weight in fund_weights.items():
        exposed_fraction = exposed_fraction_by_fund.get(ticker, 0.0)
        fund_impact = -drop_pct * exposed_fraction
        per_fund_impact[ticker] = {
            "exposed_fraction": exposed_fraction,
            "fund_impact": fund_impact,
        }
        portfolio_impact += weight * fund_impact

    return {
        "mode": mode,
        "drop_pct": drop_pct,
        "portfolio_impact": portfolio_impact,
        "per_fund": per_fund_impact,
    }
