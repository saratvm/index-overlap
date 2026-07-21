"""Holdings overlap analysis.

METHODOLOGY (shown in UI):
Pairwise overlap between fund A and fund B = sum over every security held by
both of min(weight_in_A, weight_in_B). This is the standard "holdings overlap"
metric (also used by tools like Morningstar's portfolio X-ray) — it answers
"what fraction of each fund's disclosed weight sits in a position the other
fund also holds, at the smaller of the two weights."

LIMITATION: both weight_in_A and weight_in_B come only from each fund's
disclosed top holdings (yfinance does not expose full holdings lists), so
overlap is computed on the visible portion only and is a lower-bound estimate,
not exact.
"""


def pairwise_overlap(holdings_a: list, holdings_b: list) -> float:
    weights_a = {h["symbol"]: h["weight"] for h in holdings_a}
    weights_b = {h["symbol"]: h["weight"] for h in holdings_b}
    shared = set(weights_a) & set(weights_b)
    return sum(min(weights_a[s], weights_b[s]) for s in shared)


def shared_holdings_detail(holdings_a: list, holdings_b: list) -> list:
    weights_a = {h["symbol"]: h for h in holdings_a}
    weights_b = {h["symbol"]: h for h in holdings_b}
    shared = set(weights_a) & set(weights_b)
    detail = []
    for s in shared:
        detail.append({
            "symbol": s,
            "name": weights_a[s]["name"],
            "weight_a": weights_a[s]["weight"],
            "weight_b": weights_b[s]["weight"],
            "overlap_contribution": min(weights_a[s]["weight"], weights_b[s]["weight"]),
        })
    return sorted(detail, key=lambda d: -d["overlap_contribution"])


def build_overlap_matrix(fund_holdings: dict) -> dict:
    """fund_holdings: {ticker: list[Holding]}. Returns {ticker: {ticker: overlap_fraction}}."""
    tickers = list(fund_holdings.keys())
    matrix = {t: {} for t in tickers}
    for i, a in enumerate(tickers):
        for b in tickers:
            if a == b:
                matrix[a][b] = 1.0
            else:
                matrix[a][b] = pairwise_overlap(fund_holdings[a], fund_holdings[b])
    return matrix


def flag_high_overlap_pairs(matrix: dict, threshold: float) -> list:
    tickers = list(matrix.keys())
    flagged = []
    for i, a in enumerate(tickers):
        for b in tickers[i + 1:]:
            overlap = matrix[a][b]
            if overlap >= threshold:
                flagged.append({"fund_a": a, "fund_b": b, "overlap": overlap})
    return sorted(flagged, key=lambda f: -f["overlap"])


def lookthrough_holdings(fund_holdings: dict, fund_weights: dict) -> list:
    """Aggregate individual-security weight across the whole portfolio.

    fund_weights: {ticker: portfolio_weight} (should sum to 1.0 across your funds).
    Returns securities sorted by aggregate portfolio weight, descending.
    Only covers each fund's disclosed top holdings, so totals will not sum to 1.0 -
    the gap is the "undisclosed" portion of each fund, reported alongside.
    """
    agg: dict = {}
    names: dict = {}
    for ticker, holdings in fund_holdings.items():
        pw = fund_weights.get(ticker, 0.0)
        for h in holdings:
            agg[h["symbol"]] = agg.get(h["symbol"], 0.0) + pw * h["weight"]
            names[h["symbol"]] = h["name"]

    result = [
        {"symbol": sym, "name": names[sym], "portfolio_weight": w}
        for sym, w in agg.items()
    ]
    return sorted(result, key=lambda r: -r["portfolio_weight"])


def disclosed_coverage(fund_holdings: dict) -> dict:
    """Fraction of each fund's weight that is actually visible to us (top holdings only)."""
    return {t: sum(h["weight"] for h in holdings) for t, holdings in fund_holdings.items()}
