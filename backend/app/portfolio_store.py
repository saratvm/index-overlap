"""Load/save the user's fund list to a local JSON file (data/portfolio.json).

No database, no accounts - this file is the entire persistence layer, matching
the "local session state is enough" requirement. Weights are normalized to
100% across the tracked funds for use in calculations (raw entered values are
preserved alongside).
"""
import csv
import io
import json

from . import config

# Generic example portfolio shown on first run - edit freely from the Portfolio
# tab, or delete data/portfolio.json to reset back to this default.
DEFAULT_PORTFOLIO = [
    {"ticker": "VOO", "weight_pct": 35.0},
    {"ticker": "QQQ", "weight_pct": 25.0},
    {"ticker": "VXUS", "weight_pct": 20.0},
    {"ticker": "BND", "weight_pct": 20.0},
]


def load_portfolio() -> list:
    if not config.PORTFOLIO_FILE.exists():
        save_portfolio(DEFAULT_PORTFOLIO)
        return DEFAULT_PORTFOLIO
    return json.loads(config.PORTFOLIO_FILE.read_text())


def save_portfolio(funds: list) -> list:
    cleaned = [
        {"ticker": f["ticker"].strip().upper(), "weight_pct": float(f["weight_pct"])}
        for f in funds
        if f.get("ticker", "").strip()
    ]
    config.PORTFOLIO_FILE.write_text(json.dumps(cleaned, indent=2))
    return cleaned


def normalized_weights(funds: list) -> dict:
    """{ticker: fraction} normalized to sum to 1.0 across the given funds."""
    total = sum(f["weight_pct"] for f in funds)
    if total <= 0:
        return {f["ticker"]: 0.0 for f in funds}
    return {f["ticker"]: f["weight_pct"] / total for f in funds}


def parse_csv(content: bytes) -> list:
    """Accepts a CSV with a 'ticker' column and either 'weight_pct' or 'value'."""
    text = content.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)
    if not rows:
        raise ValueError("CSV has no data rows")

    fieldnames = {f.strip().lower() for f in (reader.fieldnames or [])}
    if "ticker" not in fieldnames:
        raise ValueError("CSV must have a 'ticker' column")

    normalized_rows = [{k.strip().lower(): v for k, v in row.items()} for row in rows]

    if "weight_pct" in fieldnames:
        return [
            {"ticker": row["ticker"].strip().upper(), "weight_pct": float(row["weight_pct"])}
            for row in normalized_rows if row.get("ticker", "").strip()
        ]
    elif "value" in fieldnames:
        parsed = [
            {"ticker": row["ticker"].strip().upper(), "value": float(row["value"])}
            for row in normalized_rows if row.get("ticker", "").strip()
        ]
        total = sum(p["value"] for p in parsed)
        return [
            {"ticker": p["ticker"], "weight_pct": (p["value"] / total * 100) if total else 0.0}
            for p in parsed
        ]
    else:
        raise ValueError("CSV must have a 'weight_pct' or 'value' column")
