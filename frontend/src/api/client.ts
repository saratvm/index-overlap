// In production (e.g. deployed on Vercel), set VITE_API_BASE_URL to your
// deployed backend's URL. Falls back to localhost for local dev.
const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

// True when running a production build with no backend URL configured - the
// app would otherwise fail every request against localhost. App.tsx checks
// this to show a setup message instead of a wall of fetch errors.
export const BACKEND_NOT_CONFIGURED = import.meta.env.PROD && !import.meta.env.VITE_API_BASE_URL;

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE_URL}${path}`, {
    headers: options?.body && !(options.body instanceof FormData)
      ? { "Content-Type": "application/json" }
      : undefined,
    ...options,
  });
  if (!res.ok) {
    const detail = await res.text();
    throw new Error(`${res.status} ${res.statusText}: ${detail}`);
  }
  return res.json();
}

export interface FundEntry {
  ticker: string;
  weight_pct: number;
}

export interface PortfolioResponse {
  funds: FundEntry[];
  normalized_weights: Record<string, number>;
}

export interface FundProfile {
  ticker: string;
  name: string;
  category: string;
  family: string;
  expense_ratio: number | null;
  total_assets: number | null;
}

export interface Holding {
  symbol: string;
  name: string;
  weight: number;
}

export interface DashboardFund {
  ticker: string;
  weight_pct: number;
  normalized_weight: number;
  profile: FundProfile;
  sectors: Record<string, number>;
  geo: Record<string, number>;
  top_holdings: Holding[];
  disclosed_coverage: number;
}

export interface DashboardResponse {
  funds: DashboardFund[];
}

export interface OverlapResponse {
  matrix: Record<string, Record<string, number>>;
  threshold: number;
  flagged_pairs: { fund_a: string; fund_b: string; overlap: number }[];
  lookthrough_holdings: { symbol: string; name: string; portfolio_weight: number }[];
  disclosed_coverage: Record<string, number>;
}

export interface ReturnsResponse {
  return_periods_months: number[];
  per_fund_returns: Record<string, Record<string, number | null>>;
  portfolio_blended_chart: { date: string; value: number }[];
  per_fund_chart: Record<string, { date: string; value: number }[]>;
}

export interface ConcentrationResponse {
  tech_exposure: number;
  ai_exposure: number;
  us_exposure: number;
  avg_pairwise_overlap: number;
  risk_score: {
    score: number;
    inputs: Record<string, number>;
    weights: Record<string, number>;
  };
  ai_tickers_used: string[];
}

export interface StressTestResponse {
  mode: string;
  drop_pct: number;
  portfolio_impact: number;
  per_fund: Record<string, { exposed_fraction: number; fund_impact: number }>;
}

export interface RecommendationCandidate {
  ticker: string;
  category: string;
  profile: FundProfile;
  returns: Record<string, number | null>;
  correlation_to_portfolio: number | null;
  risk_adjusted_return_3y: number | null;
}

export interface RecommendationsResponse {
  methodology: string;
  candidates: RecommendationCandidate[];
}

export const api = {
  getPortfolio: () => request<PortfolioResponse>("/api/portfolio"),
  putPortfolio: (funds: FundEntry[]) =>
    request<PortfolioResponse>("/api/portfolio", {
      method: "PUT",
      body: JSON.stringify({ funds }),
    }),
  uploadCsv: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request<PortfolioResponse>("/api/portfolio/csv", { method: "POST", body: form });
  },
  getDashboard: () => request<DashboardResponse>("/api/dashboard"),
  getOverlap: (threshold: number) => request<OverlapResponse>(`/api/overlap?threshold=${threshold}`),
  getReturns: () => request<ReturnsResponse>("/api/returns"),
  getConcentration: (includeAdjacent: boolean) =>
    request<ConcentrationResponse>(`/api/concentration?include_adjacent=${includeAdjacent}`),
  getStressTest: (dropPct: number, mode: "tech" | "ai") =>
    request<StressTestResponse>(`/api/stress-test?drop_pct=${dropPct}&mode=${mode}`),
  getRecommendations: () => request<RecommendationsResponse>("/api/recommendations"),
  getAiTickers: () => request<{ tickers: string[] }>("/api/ai-tickers"),
  putAiTickers: (tickers: string[]) =>
    request<{ tickers: string[] }>("/api/ai-tickers", {
      method: "PUT",
      body: JSON.stringify({ tickers }),
    }),
};
