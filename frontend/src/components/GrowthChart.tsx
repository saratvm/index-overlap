import {
  CartesianGrid, Legend, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis,
} from "recharts";
import type { ReturnsResponse } from "../api/client";

const FUND_COLORS = [
  "var(--series-1)", "var(--series-2)", "var(--series-3)", "var(--series-4)", "var(--series-5)",
  "var(--series-6)", "var(--series-7)", "var(--series-8)",
];

function fmtPct(v: number | null | undefined) {
  if (v == null) return "—";
  const pct = v * 100;
  return `${pct >= 0 ? "+" : ""}${pct.toFixed(1)}%`;
}

interface Props {
  data: ReturnsResponse;
  weights: Record<string, number>;
}

export function GrowthChart({ data, weights }: Props) {
  const tickers = Object.keys(data.per_fund_chart);

  const allDates = Array.from(
    new Set(tickers.flatMap((t) => data.per_fund_chart[t].map((p) => p.date)))
  ).sort();

  const blendedByDate: Record<string, number> = {};
  data.portfolio_blended_chart.forEach((p) => { blendedByDate[p.date] = p.value; });

  const perFundByDate: Record<string, Record<string, number>> = {};
  tickers.forEach((t) => {
    perFundByDate[t] = {};
    data.per_fund_chart[t].forEach((p) => { perFundByDate[t][p.date] = p.value; });
  });

  const chartData = allDates.map((date) => {
    const row: Record<string, number | string> = { date };
    tickers.forEach((t) => {
      if (perFundByDate[t][date] != null) row[t] = perFundByDate[t][date];
    });
    if (blendedByDate[date] != null) row["Portfolio"] = blendedByDate[date];
    return row;
  });

  const blendedReturn = (months: number) => {
    let total = 0;
    let totalW = 0;
    tickers.forEach((t) => {
      const r = data.per_fund_returns[t]?.[String(months)];
      const w = weights[t] ?? 0;
      if (r != null) {
        total += w * r;
        totalW += w;
      }
    });
    return totalW > 0 ? total / totalW : null;
  };

  return (
    <div className="card">
      <h2>Historical growth comparison</h2>
      <p className="section-note">
        Indexed to 100 at the start of the chart window (~40 months back). Returns
        use dividend-adjusted close prices, so they reflect total return, not just
        price change. "Portfolio" is a weighted blend of your funds at today's
        weights, assuming no rebalancing over the window (a simplification).
      </p>

      <div style={{ width: "100%", height: 340, marginTop: 12 }}>
        <ResponsiveContainer>
          <LineChart data={chartData} margin={{ top: 8, right: 16, left: 0, bottom: 0 }}>
            <CartesianGrid stroke="var(--gridline)" vertical={false} />
            <XAxis
              dataKey="date"
              tick={{ fontSize: 11, fill: "var(--text-muted)" }}
              tickLine={false}
              axisLine={{ stroke: "var(--border)" }}
              minTickGap={40}
            />
            <YAxis
              tick={{ fontSize: 11, fill: "var(--text-muted)" }}
              tickLine={false}
              axisLine={false}
              width={44}
            />
            <Tooltip
              contentStyle={{ background: "var(--card-bg)", border: "1px solid var(--gridline)", fontSize: 12 }}
              // eslint-disable-next-line @typescript-eslint/no-explicit-any
              formatter={((value: any) => Number(value).toFixed(1)) as any}
            />
            <Legend wrapperStyle={{ fontSize: 12 }} />
            {tickers.map((t, i) => (
              <Line
                key={t}
                type="monotone"
                dataKey={t}
                stroke={FUND_COLORS[i % FUND_COLORS.length]}
                strokeWidth={2}
                dot={false}
                connectNulls
              />
            ))}
            <Line
              type="monotone"
              dataKey="Portfolio"
              stroke="var(--text-primary)"
              strokeWidth={2}
              strokeDasharray="5 4"
              dot={false}
              connectNulls
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <h2 style={{ marginTop: 24 }}>Total return summary</h2>
      <table style={{ marginTop: 8 }}>
        <thead>
          <tr>
            <th>Fund</th>
            {data.return_periods_months.map((m) => <th key={m}>{m}mo</th>)}
          </tr>
        </thead>
        <tbody>
          {tickers.map((t) => (
            <tr key={t}>
              <td>{t}</td>
              {data.return_periods_months.map((m) => (
                <td key={m}>{fmtPct(data.per_fund_returns[t]?.[String(m)])}</td>
              ))}
            </tr>
          ))}
          <tr>
            <td><strong>Portfolio (blended)</strong></td>
            {data.return_periods_months.map((m) => (
              <td key={m}><strong>{fmtPct(blendedReturn(m))}</strong></td>
            ))}
          </tr>
        </tbody>
      </table>
    </div>
  );
}
