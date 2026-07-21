import type { ConcentrationResponse, StressTestResponse } from "../api/client";

function scoreBand(score: number): "good" | "warning" | "serious" | "critical" {
  if (score < 35) return "good";
  if (score < 55) return "warning";
  if (score < 75) return "serious";
  return "critical";
}

function Bar({ label, value }: { label: string; value: number }) {
  return (
    <div className="bar-row">
      <span className="bar-label">{label}</span>
      <div className="bar-track">
        <div className="bar-fill" style={{ width: `${Math.min(value * 100, 100)}%` }} />
      </div>
      <span className="bar-value">{(value * 100).toFixed(0)}%</span>
    </div>
  );
}

interface Props {
  concentration: ConcentrationResponse;
  stress: StressTestResponse | null;
  dropPct: number;
  mode: "tech" | "ai";
  onDropPctChange: (v: number) => void;
  onModeChange: (m: "tech" | "ai") => void;
}

export function ConcentrationPanel({ concentration, stress, dropPct, mode, onDropPctChange, onModeChange }: Props) {
  const band = scoreBand(concentration.risk_score.score);

  return (
    <>
      <div className="card">
        <h2>AI / tech / US concentration</h2>
        <p className="methodology">
          <strong>Methodology:</strong> tech exposure uses each fund's full sector
          breakdown (GICS "Technology"). AI exposure look-through uses a curated,
          editable list of {concentration.ai_tickers_used.length} AI-related tickers
          matched against each fund's disclosed top holdings only — treat it as a
          floor, not a complete figure. US exposure is derived from the home country
          of disclosed top holdings, re-weighted to 100%. The risk score blends all
          three plus average pairwise overlap using weights tech 35% / AI 25% / US
          15% / overlap 25% — a judgment call, not a standard formula.
        </p>

        <div className="card-grid">
          <div className="stat-tile">
            <div className="label">Concentration risk score</div>
            <div className={`value ${band}`}>{concentration.risk_score.score.toFixed(0)} / 100</div>
          </div>
          <div className="stat-tile">
            <div className="label">Tech sector exposure</div>
            <div className="value">{(concentration.tech_exposure * 100).toFixed(0)}%</div>
          </div>
          <div className="stat-tile">
            <div className="label">AI-ticker exposure (floor)</div>
            <div className="value">{(concentration.ai_exposure * 100).toFixed(0)}%</div>
          </div>
          <div className="stat-tile">
            <div className="label">US market exposure</div>
            <div className="value">{(concentration.us_exposure * 100).toFixed(0)}%</div>
          </div>
        </div>

        <div style={{ marginTop: 18 }}>
          <Bar label="Tech sector" value={concentration.tech_exposure} />
          <Bar label="AI tickers" value={concentration.ai_exposure} />
          <Bar label="US market" value={concentration.us_exposure} />
          <Bar label="Avg. fund overlap" value={concentration.avg_pairwise_overlap} />
        </div>
      </div>

      <div className="card">
        <h2>Stress scenario</h2>
        <p className="section-note">
          Models an isolated shock to only the tech-sector (or AI-ticker) portion of
          each fund — the rest of each fund is assumed unaffected. Real drawdowns are
          correlated across sectors to some degree, so this likely understates a true
          full-market crash and instead isolates the AI/tech-specific component of a
          hypothetical drop.
        </p>

        <div className="mode-toggle">
          <button className={mode === "tech" ? "active" : ""} onClick={() => onModeChange("tech")}>Tech sector</button>
          <button className={mode === "ai" ? "active" : ""} onClick={() => onModeChange("ai")}>AI tickers</button>
        </div>

        <div className="slider-row">
          <label style={{ fontSize: 13, color: "var(--text-secondary)", whiteSpace: "nowrap" }}>
            If {mode === "tech" ? "tech" : "AI-exposed"} holdings dropped
          </label>
          <input
            type="range"
            min={0.1}
            max={0.6}
            step={0.05}
            value={dropPct}
            onChange={(e) => onDropPctChange(Number(e.target.value))}
          />
          <span className="slider-value">-{(dropPct * 100).toFixed(0)}%</span>
        </div>

        {stress && (
          <div className="stat-tile" style={{ marginTop: 8 }}>
            <div className="label">Estimated portfolio impact</div>
            <div className="value critical">{(stress.portfolio_impact * 100).toFixed(1)}%</div>
          </div>
        )}

        {stress && (
          <table style={{ marginTop: 14 }}>
            <thead>
              <tr><th>Fund</th><th>Exposed fraction</th><th>Fund impact</th></tr>
            </thead>
            <tbody>
              {Object.entries(stress.per_fund).map(([ticker, v]) => (
                <tr key={ticker}>
                  <td>{ticker}</td>
                  <td>{(v.exposed_fraction * 100).toFixed(0)}%</td>
                  <td>{(v.fund_impact * 100).toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </>
  );
}
