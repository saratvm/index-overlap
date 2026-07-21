import os
from concurrent.futures import ThreadPoolExecutor

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware

from . import config, portfolio_store
from .data_sources.factory import get_data_source
from .models import AITickersPayload, PortfolioPayload, StressTestParams
from .services import concentration, overlap
from .services import recommendations as reco_svc
from .services import returns as returns_svc

app = FastAPI(title="Index Fund Overlap Checker")

# CORS_ALLOWED_ORIGINS: comma-separated extra origins allowed to call this API
# (e.g. your deployed frontend's URL: https://your-app.vercel.app). Local dev
# origins are always allowed.
_extra_origins = [
    o.strip() for o in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",") if o.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", *_extra_origins],
    # Vercel preview deployments get a new subdomain per deploy - allow any
    # *.vercel.app origin so previews work without updating this env var each time.
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_methods=["*"],
    allow_headers=["*"],
)

RETURN_LOOKBACK_DAYS = 40 * 30  # ~40 months, covers the 36mo return period with buffer


def _fetch_fund_bundle(ticker: str) -> dict:
    src = get_data_source()
    return {
        "ticker": ticker,
        "profile": src.get_fund_profile(ticker),
        "holdings": src.get_top_holdings(ticker),
        "sectors": src.get_sector_weightings(ticker),
        "geo": src.get_geography_breakdown(ticker),
        "history": src.get_price_history(ticker, RETURN_LOOKBACK_DAYS),
    }


def _fetch_all_bundles(tickers: list) -> dict:
    with ThreadPoolExecutor(max_workers=3) as pool:
        results = list(pool.map(_fetch_fund_bundle, tickers))
    return {r["ticker"]: r for r in results}


def _current_portfolio_and_bundles():
    funds = portfolio_store.load_portfolio()
    tickers = [f["ticker"] for f in funds]
    weights = portfolio_store.normalized_weights(funds)
    bundles = _fetch_all_bundles(tickers)
    return funds, weights, bundles


@app.get("/api/portfolio")
def get_portfolio():
    funds = portfolio_store.load_portfolio()
    return {"funds": funds, "normalized_weights": portfolio_store.normalized_weights(funds)}


@app.put("/api/portfolio")
def put_portfolio(payload: PortfolioPayload):
    try:
        saved = portfolio_store.save_portfolio(payload.funds)
    except (KeyError, ValueError, TypeError) as e:
        raise HTTPException(status_code=400, detail=str(e))
    return {"funds": saved, "normalized_weights": portfolio_store.normalized_weights(saved)}


@app.post("/api/portfolio/csv")
async def upload_portfolio_csv(file: UploadFile = File(...)):
    content = await file.read()
    try:
        funds = portfolio_store.parse_csv(content)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    saved = portfolio_store.save_portfolio(funds)
    return {"funds": saved, "normalized_weights": portfolio_store.normalized_weights(saved)}


@app.get("/api/dashboard")
def get_dashboard():
    funds, weights, bundles = _current_portfolio_and_bundles()
    coverage = overlap.disclosed_coverage({t: b["holdings"] for t, b in bundles.items()})
    return {
        "funds": [
            {
                "ticker": t,
                "weight_pct": next(f["weight_pct"] for f in funds if f["ticker"] == t),
                "normalized_weight": weights[t],
                "profile": b["profile"],
                "sectors": b["sectors"],
                "geo": b["geo"],
                "top_holdings": b["holdings"],
                "disclosed_coverage": coverage[t],
            }
            for t, b in bundles.items()
        ]
    }


@app.get("/api/overlap")
def get_overlap(threshold: float = config.DEFAULT_OVERLAP_FLAG_THRESHOLD):
    funds, weights, bundles = _current_portfolio_and_bundles()
    fund_holdings = {t: b["holdings"] for t, b in bundles.items()}
    matrix = overlap.build_overlap_matrix(fund_holdings)
    flagged = overlap.flag_high_overlap_pairs(matrix, threshold)
    lookthrough = overlap.lookthrough_holdings(fund_holdings, weights)
    coverage = overlap.disclosed_coverage(fund_holdings)
    return {
        "matrix": matrix,
        "threshold": threshold,
        "flagged_pairs": flagged,
        "lookthrough_holdings": lookthrough[:25],
        "disclosed_coverage": coverage,
    }


@app.get("/api/returns")
def get_returns():
    funds, weights, bundles = _current_portfolio_and_bundles()
    per_fund = {t: returns_svc.returns_table(b["history"]) for t, b in bundles.items()}
    fund_histories = {t: b["history"] for t, b in bundles.items()}
    blended_daily = returns_svc.blended_portfolio_returns(fund_histories, weights)

    # Reconstruct a cumulative blended series for charting, indexed to 100 at start.
    chart_series = []
    cum = 100.0
    for date in sorted(blended_daily.keys()):
        cum *= (1 + blended_daily[date])
        chart_series.append({"date": date, "value": cum})

    per_fund_chart = {}
    for t, b in bundles.items():
        if not b["history"]:
            continue
        base = b["history"][0]["close"]
        per_fund_chart[t] = [
            {"date": p["date"], "value": p["close"] / base * 100}
            for p in b["history"] if base
        ]

    return {
        "return_periods_months": config.RETURN_PERIODS_MONTHS,
        "per_fund_returns": per_fund,
        "portfolio_blended_chart": chart_series,
        "per_fund_chart": per_fund_chart,
    }


@app.get("/api/concentration")
def get_concentration(include_adjacent: bool = False):
    funds, weights, bundles = _current_portfolio_and_bundles()
    fund_holdings = {t: b["holdings"] for t, b in bundles.items()}
    fund_sectors = {t: b["sectors"] for t, b in bundles.items()}
    fund_geo = {t: b["geo"] for t, b in bundles.items()}

    tech_exp = concentration.tech_exposure(fund_sectors, weights, include_adjacent)
    ai_exp = concentration.ai_exposure(fund_holdings, weights)
    us_exp = concentration.us_exposure(fund_geo, weights)

    matrix = overlap.build_overlap_matrix(fund_holdings)
    avg_overlap = concentration.average_pairwise_overlap(matrix)

    score = concentration.concentration_risk_score(tech_exp, ai_exp, us_exp, avg_overlap)

    return {
        "tech_exposure": tech_exp,
        "ai_exposure": ai_exp,
        "us_exposure": us_exp,
        "avg_pairwise_overlap": avg_overlap,
        "risk_score": score,
        "ai_tickers_used": config.get_ai_tickers(),
    }


@app.get("/api/stress-test")
def get_stress_test(drop_pct: float = 0.20, mode: str = "tech"):
    funds, weights, bundles = _current_portfolio_and_bundles()

    if mode == "ai":
        ai_tickers = set(config.get_ai_tickers())
        fund_exposure = {
            t: sum(h["weight"] for h in b["holdings"] if h["symbol"] in ai_tickers)
            for t, b in bundles.items()
        }
    else:
        fund_exposure = {
            t: b["sectors"].get("technology", 0.0) for t, b in bundles.items()
        }

    result = concentration.stress_test(fund_exposure, weights, drop_pct, mode)
    return result


@app.get("/api/recommendations")
def get_recommendations():
    funds, weights, bundles = _current_portfolio_and_bundles()
    fund_histories = {t: b["history"] for t, b in bundles.items()}
    portfolio_daily = returns_svc.blended_portfolio_returns(fund_histories, weights)

    candidate_tickers = list(config.CANDIDATE_UNIVERSE.keys())
    candidate_bundles = _fetch_all_bundles(candidate_tickers)

    candidate_data = {
        t: {
            "history": b["history"],
            "profile": b["profile"],
            "category": config.CANDIDATE_UNIVERSE[t],
        }
        for t, b in candidate_bundles.items()
    }

    ranked = reco_svc.rank_candidates(candidate_data, portfolio_daily)
    return {
        "methodology": (
            "Ranked by (1) lowest trailing correlation of daily returns to your "
            "current blended portfolio, then (2) highest 3-year risk-adjusted "
            "return (36-month return / annualized volatility, not a true Sharpe "
            "ratio - no risk-free rate is subtracted)."
        ),
        "candidates": ranked,
    }


@app.get("/api/ai-tickers")
def get_ai_tickers():
    return {"tickers": config.get_ai_tickers()}


@app.put("/api/ai-tickers")
def put_ai_tickers(payload: AITickersPayload):
    cleaned = sorted({t.strip().upper() for t in payload.tickers if t.strip()})
    config.set_ai_tickers(cleaned)
    return {"tickers": cleaned}
