# Index Fund Overlap Checker

A local web app for analyzing overlap risk, sector/geography concentration, and
diversification options across your index fund portfolio.

**This is not financial advice.** It's a personal analysis tool. All the usual
caveats about backward-looking data, approximated calculations, and free-tier
data limitations apply — see [Assumptions & limitations](#assumptions--limitations)
before drawing conclusions from it.

## What it does

- **Fund comparison dashboard** — expense ratio, category, sector mix, geography,
  and top holdings for each fund you track.
- **Holdings overlap analysis** — pairwise + portfolio-wide overlap %, a heatmap,
  and a configurable "flag pairs above X%" threshold.
- **Historical growth comparison** — total return at 3/6/12/18/24/36 months per
  fund plus a blended-portfolio line, all on one indexed chart.
- **AI/tech/US concentration risk** — exposure estimates, a blended risk score,
  and an adjustable stress-test slider ("if tech dropped X%, what happens to my
  portfolio?").
- **Diversification recommendations** — candidate funds outside AI/tech/US,
  ranked by correlation to your current portfolio and risk-adjusted return.

## Setup

Requires Python 3.9+ and Node 18+.

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. The frontend expects the backend at
`http://localhost:8000` (see `frontend/src/api/client.ts`).

## Managing your fund list

Your portfolio is stored in `backend/data/portfolio.json` (created automatically
on first run, seeded with a generic 4-fund example — VOO/QQQ/VXUS/BND). Edit it
from the **Portfolio** tab in the app:

- Add/edit/remove funds by ticker + weight (%) directly in the table.
- Or upload a CSV with a `ticker` column and either a `weight_pct` column or a
  `value` column (dollar amount — weights are derived automatically).

Weights don't need to sum to 100 — they're normalized across your tracked funds
for every calculation, and the app always shows you the entered total so you know
what's being normalized.

## Data source: free by default, Schwab-ready later

The app ships wired to **yfinance** (free, no API key, no signup) so it works
immediately. All data fetching goes through one interface —
`backend/app/data_sources/base.py` (`FundDataSource`) — so nothing outside
`data_sources/` knows or cares which provider is behind it.

To switch to Schwab (or another brokerage API) once you have credentials:

1. Register an app at https://developer.schwab.com and complete the OAuth flow
   to get an API key/secret.
2. Implement the methods in `backend/app/data_sources/schwab_source.py` against
   Schwab's endpoints, matching the return shapes already defined in `base.py`.
3. Set environment variables:
   ```bash
   export DATA_SOURCE=schwab
   export SCHWAB_API_KEY=your_key
   export SCHWAB_API_SECRET=your_secret
   ```
4. Restart the backend. No other file changes needed — routes and analytics
   services only ever call the `FundDataSource` interface.

## Deploying (optional)

This app was built as a local tool first — the backend keeps its portfolio and
cache as local JSON files and runs as a persistent process, which is a mismatch
for serverless platforms. If you want it running somewhere other than your own
machine, deploy the two halves separately:

**Backend → Render, Railway, Fly.io, or any host that runs a persistent process**
(not a serverless-functions-only platform — the backend needs `uvicorn` running
continuously). A `render.yaml` blueprint is included:

1. On Render: **New → Blueprint**, point it at this repo. It picks up
   `render.yaml` automatically (root directory `backend`, build
   `pip install -r requirements.txt`, start
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT`).
2. Set the `CORS_ALLOWED_ORIGINS` env var to your deployed frontend's URL
   (comma-separated if more than one) — see [backend/app/main.py](backend/app/main.py).
   `*.vercel.app` origins are always allowed by default so Vercel preview
   deployments work without touching this.
3. Note the backend's public URL (e.g. `https://index-overlap-backend.onrender.com`).

**Frontend → Vercel** (or Netlify, or any static host):

A root-level [vercel.json](vercel.json) tells Vercel to install/build/output
from `frontend/`, so importing this repo fresh works with zero dashboard
configuration — no need to manually set Root Directory. (If you already have a
Vercel project from before this file existed and it has Root Directory
manually set to `frontend`, either reset that back to blank/default so
`vercel.json` takes over, or just leave it — `frontend`'s own Vite setup builds
fine either way.)

1. Import the repo into Vercel (or redeploy an existing project after pulling
   this change).
2. Add an env var `VITE_API_BASE_URL` set to the backend URL from step 3 above.
3. Redeploy. The frontend reads this at build time
   (see [frontend/.env.example](frontend/.env.example) and
   [frontend/src/api/client.ts](frontend/src/api/client.ts)). Without it, a
   production build shows a "Backend not configured" screen with these same
   instructions instead of failing silently.

**Limitation:** most free/low-cost hosts for persistent processes don't
guarantee the local disk survives a redeploy or restart. Your portfolio and
cache will reset to the default example on those events — re-enter your funds
from the Portfolio tab, or swap `portfolio_store.py` for a real database if you
need it to survive redeploys.

## Assumptions & limitations

These are stated in the UI next to the relevant numbers, collected here for
reference:

**Holdings data is partial.** yfinance exposes each ETF's *top* disclosed
holdings only (typically 10–25 names), not the complete underlying holdings
list. Every overlap, look-through, and AI-exposure calculation is therefore
based on the visible portion of each fund and is a **lower-bound estimate**,
not an exact figure. "Disclosed coverage" (shown in the Dashboard tab) tells
you what fraction of each fund is actually visible to the app.

**Overlap methodology.** For a fund pair, overlap % = the sum, over every
security both funds hold, of the smaller of the two funds' weights in that
security (the standard approach used by tools like Morningstar's portfolio
X-ray). This is symmetric and computed only on disclosed holdings.

**Geography is inferred, not disclosed.** yfinance doesn't expose a fund-level
country breakdown, so the app looks up the home country of each disclosed top
holding and re-weights to 100% across those names. This assumes the
undisclosed remainder of the fund has a similar country mix — reasonable for
broad-market US index funds, less reliable for funds with concentrated or
unusual country exposure.

**"AI exposure" has no standard definition.** The app uses a curated, editable
list of tickers widely considered AI-driven (chipmakers, hyperscalers,
AI-infrastructure/software — see `backend/data/ai_tech_tags.json`, editable via
the API). This is a judgment call you're meant to second-guess and adjust.
Because it's also limited to disclosed top holdings, treat the reported AI
exposure % as a **floor**, not a ceiling.

**Tech sector exposure is more reliable than AI exposure**, because it comes
from each fund's *complete* sector breakdown (GICS "Technology"), not just top
holdings. Communication Services (Google, Meta, etc.) is reported separately by
GICS but is toggleable as "tech-adjacent" in the concentration methodology.

**Concentration risk score is a custom blend, not an industry standard.**
Score = 100 × (0.35 × tech exposure + 0.25 × AI exposure + 0.15 × US exposure +
0.25 × average pairwise overlap). The weights are a judgment call, shown
explicitly in the UI (`backend/app/config.py: RISK_SCORE_WEIGHTS`) so you can
change them if you disagree.

**Stress test is an isolated-shock model, not a market-crash simulation.** It
applies the drop percentage only to each fund's tech (or AI-ticker) exposed
fraction and assumes the rest of the fund is unaffected. Real drawdowns are
correlated across sectors to some degree, so this likely *understates* a true
broad-market crash — it isolates the AI/tech-specific component of a
hypothetical drop, which is what was asked for, but don't read it as "this is
the worst case."

**Recommendation correlation and risk-adjusted return are backward-looking**,
computed over whatever price history is available (up to ~3 years via
yfinance's daily data). Risk-adjusted return = 36-month total return ÷
annualized daily-return volatility — a simple return-per-unit-of-risk proxy,
**not a true Sharpe ratio** (no risk-free rate is subtracted). Past behavior is
not a guarantee of future correlation or returns.

**Candidate universe is hand-picked and non-exhaustive** (see
`backend/app/config.py: CANDIDATE_UNIVERSE`) — a reasonable starting screen
across emerging markets, international developed, value/dividend, bonds, and
non-tech sectors, not a recommendation of those specific products over
alternatives.

**Free data has gaps.** Yahoo Finance occasionally times out or rate-limits
under load; the app retries with backoff and falls back to the last
successfully cached value where possible, but a fund with no prior cache and a
persistent network issue will surface an error instead of silently showing
wrong data.

## Troubleshooting

- **First load is slow / a tab times out**: the first request for any ticker
  has to hit Yahoo Finance live (including a per-holding country lookup for
  geography breakdowns); everything is cached afterward per the TTLs in
  `backend/app/config.py`. Wait it out once, it's fast on every subsequent load.
- **"curl: (28) Operation timed out"** in the backend logs: Yahoo Finance
  rate-limited or hiccuped. The app retries automatically with backoff; if it
  still fails, wait a minute and retry the request from the UI.
- **CORS errors in the browser console**: the backend only allows
  `http://localhost:5173` / `127.0.0.1:5173` by default (see
  `app.add_middleware(CORSMiddleware, ...)` in `backend/app/main.py`) — update
  `allow_origins` if you run the frontend on a different port or host.

## Architecture

```
backend/
  app/
    main.py                    FastAPI routes
    config.py                  data-source selection, thresholds, AI ticker list
    data_sources/
      base.py                  FundDataSource interface — the swap point
      yfinance_source.py       today's implementation (free, no key)
      schwab_source.py         stub for later
      factory.py               picks implementation based on config.DATA_SOURCE
    services/
      overlap.py                pairwise/portfolio overlap, look-through holdings
      returns.py                multi-period total return, blended portfolio series
      concentration.py          tech/AI/US exposure, risk score, stress test
      recommendations.py        candidate ranking (correlation + risk-adjusted return)
    portfolio_store.py          load/save data/portfolio.json, CSV parsing
    cache.py                    file-based TTL cache to avoid hammering Yahoo
  data/
    portfolio.json               your fund list (created on first run)
    ai_tech_tags.json             editable AI-ticker list (created on first run)
    cache/                        cached API responses

frontend/
  src/
    api/client.ts                typed fetch wrappers for every backend route
    components/                  one component per tab/panel
    App.tsx                      tabs, data loading/caching, portfolio state
```

No database and no accounts — `backend/data/portfolio.json` plus the file cache
are the entire persistence layer, matching "local session state is enough."

## Contributing

Issues and pull requests are welcome — this started as a personal tool, so
expect rough edges. If you add a new data source, sector-classification
tweak, or recommendation-ranking method, please keep the methodology
explanations in the UI and this README in sync with the code.

## License

[MIT](LICENSE) — use it, fork it, adapt it. See the license file for the full
terms and the standard "as is, no warranty" disclaimer.
