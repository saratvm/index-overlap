import type { DashboardFund } from "../api/client";

function topSectors(sectors: Record<string, number>, n: number) {
  return Object.entries(sectors)
    .sort((a, b) => b[1] - a[1])
    .slice(0, n)
    .map(([name, w]) => `${name.replace(/_/g, " ")} ${(w * 100).toFixed(0)}%`)
    .join(", ");
}

export function FundDashboard({ funds }: { funds: DashboardFund[] }) {
  return (
    <div className="card">
      <h2>Fund comparison</h2>
      <p className="section-note">
        Expense ratio and category come from each fund's public profile. Sector
        weights cover the fund's full portfolio; top holdings and "disclosed
        coverage" are limited to what Yahoo Finance publishes (typically the top
        10-25 names) — see the Overlap tab for why this matters.
      </p>
      <div className="heatmap-wrap" style={{ marginTop: 12 }}>
        <table>
          <thead>
            <tr>
              <th>Fund</th>
              <th>Category</th>
              <th>Weight</th>
              <th>Expense ratio</th>
              <th>US exposure</th>
              <th>Top sectors</th>
              <th>Disclosed coverage</th>
            </tr>
          </thead>
          <tbody>
            {funds.map((f) => (
              <tr key={f.ticker}>
                <td>
                  <strong>{f.ticker}</strong>
                  <div className="section-note">{f.profile.name}</div>
                </td>
                <td>{f.profile.category}</td>
                <td>{(f.normalized_weight * 100).toFixed(1)}%</td>
                <td>{f.profile.expense_ratio != null ? `${f.profile.expense_ratio.toFixed(2)}%` : "—"}</td>
                <td>{f.geo["United States"] != null ? `${(f.geo["United States"] * 100).toFixed(0)}%` : "—"}</td>
                <td style={{ maxWidth: 260 }}>{topSectors(f.sectors, 3)}</td>
                <td>{(f.disclosed_coverage * 100).toFixed(0)}%</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <h2 style={{ marginTop: 24 }}>Top holdings by fund</h2>
      <div className="card-grid" style={{ marginTop: 10 }}>
        {funds.map((f) => (
          <div className="stat-tile" key={f.ticker}>
            <div className="label">{f.ticker}</div>
            {f.top_holdings.slice(0, 6).map((h) => (
              <div key={h.symbol} style={{ display: "flex", justifyContent: "space-between", fontSize: 13, padding: "3px 0" }}>
                <span>{h.symbol}</span>
                <span style={{ color: "var(--text-muted)" }}>{(h.weight * 100).toFixed(1)}%</span>
              </div>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}
