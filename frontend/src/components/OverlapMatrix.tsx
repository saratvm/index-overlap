import type { OverlapResponse } from "../api/client";

const SEQ_STEPS = [
  { max: 0.05, color: "var(--seq-100)" },
  { max: 0.15, color: "#9ec5f4" },
  { max: 0.3, color: "var(--seq-300)" },
  { max: 0.5, color: "#4b8de0" },
  { max: 0.75, color: "var(--seq-500)" },
  { max: 1.01, color: "var(--seq-700)" },
];

function colorFor(value: number) {
  const step = SEQ_STEPS.find((s) => value <= s.max) ?? SEQ_STEPS[SEQ_STEPS.length - 1];
  return step.color;
}

function textColorFor(value: number) {
  return value > 0.3 ? "#ffffff" : "var(--text-primary)";
}

interface Props {
  data: OverlapResponse;
  threshold: number;
  onThresholdChange: (v: number) => void;
}

export function OverlapMatrix({ data, threshold, onThresholdChange }: Props) {
  const tickers = Object.keys(data.matrix);

  return (
    <div className="card">
      <h2>Holdings overlap</h2>
      <p className="methodology">
        <strong>Methodology:</strong> for each fund pair, overlap % = the sum, over
        every security both funds hold, of the smaller of the two funds' weights in
        that security. This is computed only on each fund's disclosed top holdings
        (Yahoo Finance doesn't expose full holdings lists), so it's a lower-bound
        estimate of true overlap, not exact.
      </p>

      <div className="slider-row">
        <label style={{ fontSize: 13, color: "var(--text-secondary)", whiteSpace: "nowrap" }}>
          Flag pairs above
        </label>
        <input
          type="range"
          min={0.05}
          max={0.8}
          step={0.05}
          value={threshold}
          onChange={(e) => onThresholdChange(Number(e.target.value))}
        />
        <span className="slider-value">{(threshold * 100).toFixed(0)}%</span>
      </div>

      <div className="heatmap-wrap">
        <table className="heatmap">
          <thead>
            <tr>
              <th></th>
              {tickers.map((t) => <th key={t}>{t}</th>)}
            </tr>
          </thead>
          <tbody>
            {tickers.map((rowT) => (
              <tr key={rowT}>
                <td className="row-label">{rowT}</td>
                {tickers.map((colT) => {
                  const v = data.matrix[rowT][colT];
                  return (
                    <td key={colT} style={{ background: colorFor(v), color: textColorFor(v) }}>
                      {(v * 100).toFixed(0)}%
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <div className="legend">
        <span><span className="swatch" style={{ background: "var(--seq-100)" }} />Low overlap</span>
        <span><span className="swatch" style={{ background: "var(--seq-500)" }} />Moderate</span>
        <span><span className="swatch" style={{ background: "var(--seq-700)" }} />High overlap</span>
      </div>

      {data.flagged_pairs.length > 0 && (
        <>
          <h2 style={{ marginTop: 20 }}>Flagged pairs (&gt;{(threshold * 100).toFixed(0)}%)</h2>
          <ul className="flagged-list">
            {data.flagged_pairs.map((p) => (
              <li key={`${p.fund_a}-${p.fund_b}`}>
                <span>{p.fund_a} ↔ {p.fund_b}</span>
                <span className="pct">{(p.overlap * 100).toFixed(1)}%</span>
              </li>
            ))}
          </ul>
        </>
      )}

      <h2 style={{ marginTop: 20 }}>Look-through: top shared positions</h2>
      <p className="section-note">
        Aggregating each security's weight across your whole portfolio (fund weight ×
        holding weight within fund). Only covers disclosed holdings — coverage per
        fund shown in the Dashboard tab.
      </p>
      <table style={{ marginTop: 8 }}>
        <thead>
          <tr><th>Security</th><th>Portfolio weight</th></tr>
        </thead>
        <tbody>
          {data.lookthrough_holdings.slice(0, 10).map((h) => (
            <tr key={h.symbol}>
              <td>{h.symbol} <span className="section-note">{h.name}</span></td>
              <td>{(h.portfolio_weight * 100).toFixed(2)}%</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
