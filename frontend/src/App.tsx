import { useEffect, useState } from "react";
import "./App.css";
import { api, BACKEND_NOT_CONFIGURED } from "./api/client";
import type {
  ConcentrationResponse, DashboardResponse, FundEntry, OverlapResponse,
  RecommendationsResponse, ReturnsResponse, StressTestResponse,
} from "./api/client";
import { ConcentrationPanel } from "./components/ConcentrationPanel";
import { Disclaimer } from "./components/Disclaimer";
import { FundDashboard } from "./components/FundDashboard";
import { GrowthChart } from "./components/GrowthChart";
import { OverlapMatrix } from "./components/OverlapMatrix";
import { PortfolioInput } from "./components/PortfolioInput";
import { RecommendationsPanel } from "./components/RecommendationsPanel";

type Tab = "portfolio" | "dashboard" | "overlap" | "growth" | "concentration" | "recommendations";

const TABS: { id: Tab; label: string }[] = [
  { id: "portfolio", label: "Portfolio" },
  { id: "dashboard", label: "Fund Dashboard" },
  { id: "overlap", label: "Overlap Analysis" },
  { id: "growth", label: "Growth Comparison" },
  { id: "concentration", label: "Concentration Risk" },
  { id: "recommendations", label: "Recommendations" },
];

function App() {
  const [tab, setTab] = useState<Tab>("portfolio");
  const [funds, setFunds] = useState<FundEntry[]>([]);
  const [weights, setWeights] = useState<Record<string, number>>({});
  const [portfolioLoaded, setPortfolioLoaded] = useState(false);

  const [dashboard, setDashboard] = useState<DashboardResponse | null>(null);
  const [overlap, setOverlap] = useState<OverlapResponse | null>(null);
  const [overlapThreshold, setOverlapThreshold] = useState(0.3);
  const [returns, setReturns] = useState<ReturnsResponse | null>(null);
  const [concentration, setConcentration] = useState<ConcentrationResponse | null>(null);
  const [stress, setStress] = useState<StressTestResponse | null>(null);
  const [dropPct, setDropPct] = useState(0.2);
  const [stressMode, setStressMode] = useState<"tech" | "ai">("tech");
  const [recommendations, setRecommendations] = useState<RecommendationsResponse | null>(null);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (BACKEND_NOT_CONFIGURED) return;
    api.getPortfolio().then((res) => {
      setFunds(res.funds);
      setWeights(res.normalized_weights);
      setPortfolioLoaded(true);
    });
  }, []);

  const invalidateAll = () => {
    setDashboard(null);
    setOverlap(null);
    setReturns(null);
    setConcentration(null);
    setStress(null);
    setRecommendations(null);
  };

  const handlePortfolioSaved = (savedFunds: FundEntry[]) => {
    setFunds(savedFunds);
    const total = savedFunds.reduce((s, f) => s + f.weight_pct, 0);
    const nw: Record<string, number> = {};
    savedFunds.forEach((f) => { nw[f.ticker] = total > 0 ? f.weight_pct / total : 0; });
    setWeights(nw);
    invalidateAll();
  };

  useEffect(() => {
    if (!portfolioLoaded || funds.length === 0) return;
    let cancelled = false;
    setError(null);

    const load = async () => {
      try {
        if (tab === "dashboard" && !dashboard) {
          setLoading(true);
          const res = await api.getDashboard();
          if (!cancelled) setDashboard(res);
        } else if (tab === "overlap" && !overlap) {
          setLoading(true);
          const res = await api.getOverlap(overlapThreshold);
          if (!cancelled) setOverlap(res);
        } else if (tab === "growth" && !returns) {
          setLoading(true);
          const res = await api.getReturns();
          if (!cancelled) setReturns(res);
        } else if (tab === "concentration") {
          setLoading(true);
          if (!concentration) {
            const res = await api.getConcentration(false);
            if (!cancelled) setConcentration(res);
          }
          const stressRes = await api.getStressTest(dropPct, stressMode);
          if (!cancelled) setStress(stressRes);
        } else if (tab === "recommendations" && !recommendations) {
          setLoading(true);
          const res = await api.getRecommendations();
          if (!cancelled) setRecommendations(res);
        }
      } catch (e) {
        if (!cancelled) setError(e instanceof Error ? e.message : String(e));
      } finally {
        if (!cancelled) setLoading(false);
      }
    };
    load();
    return () => { cancelled = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [tab, portfolioLoaded, funds.length, overlapThreshold, dropPct, stressMode]);

  const refetchOverlap = async (threshold: number) => {
    setOverlapThreshold(threshold);
    setLoading(true);
    try {
      const res = await api.getOverlap(threshold);
      setOverlap(res);
    } finally {
      setLoading(false);
    }
  };

  if (BACKEND_NOT_CONFIGURED) {
    return (
      <div className="app">
        <div className="app-header">
          <div>
            <h1>Index Fund Overlap Checker</h1>
            <div className="subtitle">Overlap risk, concentration, and diversification analysis for your index funds</div>
          </div>
        </div>
        <div className="card">
          <h2>Backend not configured</h2>
          <p className="section-note" style={{ marginTop: 8 }}>
            This is a production build with no <code>VITE_API_BASE_URL</code> set,
            so there's no backend to talk to yet. This frontend needs a separately
            deployed backend (Vercel doesn't run the Python/FastAPI server) — see{" "}
            <a href="https://github.com/saratvm/index-overlap#deploying-optional" target="_blank" rel="noreferrer">
              the Deploying section of the README
            </a>{" "}
            for the two-step setup:
          </p>
          <ol className="section-note" style={{ marginTop: 8, paddingLeft: 18 }}>
            <li>Deploy <code>backend/</code> to Render, Railway, or Fly.io (a <code>render.yaml</code> blueprint is included).</li>
            <li>In this Vercel project's settings, add an environment variable <code>VITE_API_BASE_URL</code> set to that backend's URL, then redeploy.</li>
          </ol>
        </div>
      </div>
    );
  }

  return (
    <div className="app">
      <div className="app-header">
        <div>
          <h1>Index Fund Overlap Checker</h1>
          <div className="subtitle">Overlap risk, concentration, and diversification analysis for your index funds</div>
        </div>
      </div>

      <Disclaimer />

      <div className="tabs">
        {TABS.map((t) => (
          <button
            key={t.id}
            className={`tab ${tab === t.id ? "active" : ""}`}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>

      {tab === "portfolio" && (
        <PortfolioInput funds={funds} onSaved={handlePortfolioSaved} />
      )}

      {tab !== "portfolio" && funds.length === 0 && portfolioLoaded && (
        <div className="card">Add at least one fund in the Portfolio tab to see analysis.</div>
      )}

      {error && <div className="error-box">{error}</div>}
      {loading && <div className="loading">Loading market data… this can take a few seconds on first load.</div>}

      {!loading && tab === "dashboard" && dashboard && <FundDashboard funds={dashboard.funds} />}

      {!loading && tab === "overlap" && overlap && (
        <OverlapMatrix data={overlap} threshold={overlapThreshold} onThresholdChange={refetchOverlap} />
      )}

      {!loading && tab === "growth" && returns && <GrowthChart data={returns} weights={weights} />}

      {!loading && tab === "concentration" && concentration && (
        <ConcentrationPanel
          concentration={concentration}
          stress={stress}
          dropPct={dropPct}
          mode={stressMode}
          onDropPctChange={setDropPct}
          onModeChange={setStressMode}
        />
      )}

      {!loading && tab === "recommendations" && recommendations && (
        <RecommendationsPanel data={recommendations} />
      )}
    </div>
  );
}

export default App;
