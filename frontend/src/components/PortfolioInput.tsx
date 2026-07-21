import { useEffect, useRef, useState } from "react";
import type { FundEntry } from "../api/client";
import { api } from "../api/client";

interface Props {
  funds: FundEntry[];
  onSaved: (funds: FundEntry[]) => void;
}

export function PortfolioInput({ funds, onSaved }: Props) {
  const [rows, setRows] = useState<FundEntry[]>(funds);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setRows(funds);
  }, [funds]);
  const [error, setError] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const totalPct = rows.reduce((sum, r) => sum + (Number(r.weight_pct) || 0), 0);

  const updateRow = (i: number, field: keyof FundEntry, value: string) => {
    const next = [...rows];
    next[i] = { ...next[i], [field]: field === "weight_pct" ? Number(value) : value };
    setRows(next);
  };

  const addRow = () => setRows([...rows, { ticker: "", weight_pct: 0 }]);
  const removeRow = (i: number) => setRows(rows.filter((_, idx) => idx !== i));

  const save = async () => {
    setSaving(true);
    setError(null);
    try {
      const cleaned = rows.filter((r) => r.ticker.trim());
      const res = await api.putPortfolio(cleaned);
      setRows(res.funds);
      onSaved(res.funds);
    } catch (e) {
      setError(e instanceof Error ? e.message : String(e));
    } finally {
      setSaving(false);
    }
  };

  const handleCsvChange = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    setSaving(true);
    setError(null);
    try {
      const res = await api.uploadCsv(file);
      setRows(res.funds);
      onSaved(res.funds);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSaving(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  return (
    <div className="card portfolio-form">
      <h2>Your funds</h2>
      <p className="section-note">
        Enter ticker + weight (%). Weights don't need to sum to 100 — they're
        normalized across your tracked funds for all calculations.
      </p>
      <table>
        <thead>
          <tr>
            <th>Ticker</th>
            <th>Weight (%)</th>
            <th></th>
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i}>
              <td>
                <input
                  value={row.ticker}
                  placeholder="e.g. VOO"
                  onChange={(e) => updateRow(i, "ticker", e.target.value.toUpperCase())}
                />
              </td>
              <td>
                <input
                  type="number"
                  step="0.01"
                  value={row.weight_pct}
                  onChange={(e) => updateRow(i, "weight_pct", e.target.value)}
                />
              </td>
              <td>
                <button className="btn small danger" onClick={() => removeRow(i)}>
                  Remove
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="weight-sum-note">Entered total: {totalPct.toFixed(2)}%</p>
      <div className="toolbar">
        <button className="btn" onClick={addRow}>+ Add fund</button>
        <button className="btn primary" onClick={save} disabled={saving}>
          {saving ? "Saving…" : "Save portfolio"}
        </button>
        <button className="btn" onClick={() => fileInputRef.current?.click()} disabled={saving}>
          Upload CSV
        </button>
        <input
          ref={fileInputRef}
          type="file"
          accept=".csv"
          style={{ display: "none" }}
          onChange={handleCsvChange}
        />
        <span className="section-note">CSV needs a "ticker" column and either "weight_pct" or "value"</span>
      </div>
      {error && <p className="error-box">{error}</p>}
    </div>
  );
}
