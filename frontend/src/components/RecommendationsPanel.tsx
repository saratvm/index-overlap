import type { RecommendationsResponse } from "../api/client";

function fmtPct(v: number | null | undefined, digits = 1) {
  if (v == null) return "—";
  return `${(v * 100).toFixed(digits)}%`;
}

function fmtCorr(v: number | null) {
  if (v == null) return "—";
  return v.toFixed(2);
}

export function RecommendationsPanel({ data }: { data: RecommendationsResponse }) {
  return (
    <div className="card">
      <h2>Diversification recommendations</h2>
      <p className="methodology">
        <strong>Methodology:</strong> {data.methodology}
      </p>
      <p className="section-note">
        Candidate universe is a hand-picked, non-exhaustive set of well-known
        low-cost index funds outside AI/tech/US concentration (emerging markets,
        international developed, value/dividend, bonds, healthcare/energy/materials
        sectors) — not a recommendation of these specific products, just a
        reasonable starting screen. Correlation and risk-adjusted return are
        backward-looking over available price history (up to ~3 years).
      </p>

      <div className="heatmap-wrap" style={{ marginTop: 12 }}>
        <table>
          <thead>
            <tr>
              <th>#</th>
              <th>Ticker</th>
              <th>Category</th>
              <th>Expense ratio</th>
              <th>Corr. to your portfolio</th>
              <th>Risk-adj. return (3y)</th>
              <th>12mo return</th>
              <th>36mo return</th>
            </tr>
          </thead>
          <tbody>
            {data.candidates.map((c, i) => (
              <tr key={c.ticker}>
                <td>{i + 1}</td>
                <td>
                  <strong>{c.ticker}</strong>
                  <div className="section-note">{c.profile.name}</div>
                </td>
                <td><span className="category-tag">{c.category}</span></td>
                <td>{c.profile.expense_ratio != null ? `${c.profile.expense_ratio.toFixed(2)}%` : "—"}</td>
                <td>{fmtCorr(c.correlation_to_portfolio)}</td>
                <td>{c.risk_adjusted_return_3y != null ? c.risk_adjusted_return_3y.toFixed(2) : "—"}</td>
                <td>{fmtPct(c.returns["12"])}</td>
                <td>{fmtPct(c.returns["36"])}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
