"""Central config: data-source selection and analysis assumptions.

Swapping to a real brokerage API (e.g. Schwab) later is a one-line change:
set DATA_SOURCE="schwab" and fill in SCHWAB_API_KEY / SCHWAB_API_SECRET below
(or via environment variables of the same name). No other file needs to change.
"""
import json
import os
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

# --- Data source selection -------------------------------------------------
DATA_SOURCE = os.environ.get("DATA_SOURCE", "yfinance")  # "yfinance" | "schwab"
SCHWAB_API_KEY = os.environ.get("SCHWAB_API_KEY", "")
SCHWAB_API_SECRET = os.environ.get("SCHWAB_API_SECRET", "")

# --- Cache TTLs (seconds) ---------------------------------------------------
TTL_PROFILE = 24 * 3600       # fund name/category/expense ratio - rarely changes
TTL_HOLDINGS = 24 * 3600      # top holdings/sector weights - updates ~daily at most
TTL_PRICE_HISTORY = 6 * 3600  # price history - refresh a few times a day
TTL_COMPANY_COUNTRY = 30 * 24 * 3600  # a company's home country basically never changes

# --- Overlap analysis --------------------------------------------------------
DEFAULT_OVERLAP_FLAG_THRESHOLD = 0.30  # flag fund pairs with >30% overlap by default

# --- Concentration risk score methodology -----------------------------------
# score (0-100) = 100 * weighted sum of four 0-1 inputs. Weights are a
# judgment call, not a standard formula - shown explicitly in the UI so you
# can second-guess them:
#   - tech sector exposure (full-fund, sector_weightings-based): most complete signal
#   - AI-ticker look-through exposure (top-holdings-based, approximate/floor)
#   - US market exposure (geography, derived from top-holdings country lookup)
#   - average pairwise holdings overlap across your funds
RISK_SCORE_WEIGHTS = {
    "tech_exposure": 0.35,
    "ai_exposure": 0.25,
    "us_exposure": 0.15,
    "avg_overlap": 0.25,
}

# --- Return periods (months) shown in growth comparison ---------------------
RETURN_PERIODS_MONTHS = [3, 6, 12, 18, 24, 36]

# --- AI/tech classification ---------------------------------------------------
# ASSUMPTION: there is no standard "AI exposure" taxonomy. This is a curated,
# editable list of companies widely considered AI-driven (chipmakers, hyperscalers/
# model builders, AI-infrastructure/software). Stored as an editable JSON file so
# you can add/remove tickers from the UI without touching code.
AI_TAGS_FILE = DATA_DIR / "ai_tech_tags.json"

DEFAULT_AI_TICKERS = [
    "NVDA", "MSFT", "GOOGL", "GOOG", "META", "AMZN", "AVGO", "AMD",
    "ORCL", "CRM", "PLTR", "TSM", "SMCI", "MU", "ADBE", "NOW", "SNOW",
    "PANW", "ARM", "DELL", "IBM", "TSLA",
]

# GICS sector name as reported by yfinance's sector_weightings
TECH_SECTOR_KEYS = ["technology"]
# Communication Services holds GOOGL/META/etc. which most people mentally lump
# into "tech" even though GICS classifies them separately. Toggle-able in the UI.
TECH_ADJACENT_SECTOR_KEYS = ["communication_services"]


def _ensure_ai_tags_file():
    if not AI_TAGS_FILE.exists():
        AI_TAGS_FILE.write_text(json.dumps({"ai_tickers": DEFAULT_AI_TICKERS}, indent=2))


def get_ai_tickers() -> list:
    _ensure_ai_tags_file()
    data = json.loads(AI_TAGS_FILE.read_text())
    return data.get("ai_tickers", DEFAULT_AI_TICKERS)


def set_ai_tickers(tickers: list) -> None:
    AI_TAGS_FILE.write_text(json.dumps({"ai_tickers": tickers}, indent=2))


PORTFOLIO_FILE = DATA_DIR / "portfolio.json"

# --- Diversification candidate universe -------------------------------------
# ASSUMPTION: a hand-picked, editable set of well-known low-cost index funds
# outside AI/tech/US concentration, grouped by category. Not exhaustive or
# a recommendation of these specific products - just a reasonable starting
# universe to screen against your current portfolio.
CANDIDATE_UNIVERSE = {
    "VWO": "Emerging Markets",
    "IEMG": "Emerging Markets",
    "VXUS": "International (All ex-US)",
    "VEA": "International Developed",
    "IEFA": "International Developed",
    "VTV": "US Value",
    "SCHD": "US Dividend/Value",
    "VYM": "US High Dividend",
    "BND": "US Total Bond Market",
    "AGG": "US Aggregate Bond",
    "VGIT": "US Intermediate Treasury",
    "VHT": "Healthcare Sector",
    "XLV": "Healthcare Sector",
    "XLE": "Energy Sector",
    "VDE": "Energy Sector",
    "XLB": "Materials Sector",
}
