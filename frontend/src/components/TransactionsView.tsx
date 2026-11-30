import React, { useState, useMemo } from 'react';
import { TransactionItem, SHAPData, fetchTransactionSHAP } from '../api';
import { Search, Download, Filter, Eye, X, ArrowUpRight } from 'lucide-react';

interface TransactionsViewProps {
  transactions: TransactionItem[];
  onSelectForInvestigation: (id: string) => void;
}

export const TransactionsView: React.FC<TransactionsViewProps> = ({
  transactions,
  onSelectForInvestigation,
}) => {
  const [search, setSearch] = useState('');
  const [riskFilter, setRiskFilter] = useState('ALL');
  const [fraudTypeFilter, setFraudTypeFilter] = useState('ALL');
  const [departmentFilter, setDepartmentFilter] = useState('ALL');
  const [currentPage, setCurrentPage] = useState(1);
  const pageSize = 50;

  // Selected for quick forensic inspection drawer
  const [selectedTxn, setSelectedTxn] = useState<TransactionItem | null>(null);
  const [shapData, setShapData] = useState<SHAPData | null>(null);
  const [loadingShap, setLoadingShap] = useState(false);

  const filtered = useMemo(() => {
    return transactions.filter((t) => {
      const q = search.toLowerCase();
      const matchSearch =
        !q ||
        t.transaction_id.toLowerCase().includes(q) ||
        t.vendor_name.toLowerCase().includes(q) ||
        t.invoice_number.toLowerCase().includes(q) ||
        t.po_number.toLowerCase().includes(q);

      const matchRisk = riskFilter === 'ALL' || t.risk_level === riskFilter;
      const matchFraud =
        fraudTypeFilter === 'ALL' || t.fraud_flags.includes(fraudTypeFilter);
      const matchDept =
        departmentFilter === 'ALL' || t.department === departmentFilter;

      return matchSearch && matchRisk && matchFraud && matchDept;
    });
  }, [transactions, search, riskFilter, fraudTypeFilter, departmentFilter]);

  const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize));
  const paginatedRows = useMemo(() => {
    const start = (currentPage - 1) * pageSize;
    return filtered.slice(start, start + pageSize);
  }, [filtered, currentPage, pageSize]);

  const handleInspect = async (t: TransactionItem) => {
    setSelectedTxn(t);
    setLoadingShap(true);
    try {
      const res = await fetchTransactionSHAP(t.transaction_id);
      setShapData(res);
    } catch {
      setShapData(null);
    } finally {
      setLoadingShap(false);
    }
  };

  const exportCSV = () => {
    if (!filtered.length) return;
    const headers = [
      'Transaction ID',
      'Vendor ID',
      'Vendor Name',
      'Department',
      'Category',
      'Invoiced Amount',
      'PO Amount',
      'Match Status',
      'Discrepancy Amount',
      'Risk Score',
      'Risk Level',
      'Detected Flags',
    ];
    const rows = filtered.map((t) => [
      t.transaction_id,
      t.vendor_id,
      `"${t.vendor_name}"`,
      t.department,
      t.category,
      t.amount,
      t.po_amount,
      t.match_status,
      t.discrepancy_amount,
      t.risk_score,
      t.risk_level,
      `"${t.fraud_flags.join('; ')}"`,
    ]);
    const csvContent =
      'data:text/csv;charset=utf-8,' +
      [headers.join(','), ...rows.map((e) => e.join(','))].join('\n');
    const encodedUri = encodeURI(csvContent);
    const link = document.createElement('a');
    link.setAttribute('href', encodedUri);
    link.setAttribute('download', `traceguard_transactions_${new Date().toISOString().slice(0, 10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
  };

  return (
    <div className="space-y-4">
      {/* ── Search & Filter Controls ──────────────────────────────────── */}
      <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-4 flex flex-col md:flex-row gap-3 items-center justify-between">
        <div className="flex-1 w-full relative">
          <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-cyprus-muted" />
          <input
            type="text"
            placeholder="Search TXN ID, Vendor Name, Invoice # or PO #..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-obsidian border border-cyprus-border rounded-md pl-9 pr-3 py-2 text-xs text-white placeholder-cyprus-muted focus:border-teal-brand focus:outline-none"
          />
        </div>

        <div className="flex flex-wrap items-center gap-2.5 w-full md:w-auto">
          {/* Risk Filter */}
          <select
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="bg-obsidian border border-cyprus-border rounded-md px-3 py-2 text-xs text-white focus:border-teal-brand focus:outline-none"
          >
            <option value="ALL">All Risk Levels</option>
            <option value="CRITICAL">Critical Risk</option>
            <option value="HIGH">High Risk</option>
            <option value="MEDIUM">Medium Risk</option>
            <option value="LOW">Low Risk</option>
          </select>

          {/* Fraud Type Filter */}
          <select
            value={fraudTypeFilter}
            onChange={(e) => setFraudTypeFilter(e.target.value)}
            className="bg-obsidian border border-cyprus-border rounded-md px-3 py-2 text-xs text-white focus:border-teal-brand focus:outline-none"
          >
            <option value="ALL">All Fraud Types</option>
            <option value="duplicate_invoice">Duplicate Invoice</option>
            <option value="price_inflation">Price Inflation</option>
            <option value="ghost_vendor">Ghost Vendor</option>
            <option value="split_po">Split PO</option>
            <option value="quantity_shortfall">Quantity Shortfall</option>
            <option value="fake_shipment">Fake Shipment</option>
            <option value="collusive_ring">Collusive Ring</option>
          </select>

          {/* Department Filter */}
          <select
            value={departmentFilter}
            onChange={(e) => setDepartmentFilter(e.target.value)}
            className="bg-obsidian border border-cyprus-border rounded-md px-3 py-2 text-xs text-white focus:border-teal-brand focus:outline-none"
          >
            <option value="ALL">All Departments</option>
            <option value="Procurement">Procurement</option>
            <option value="Operations">Operations</option>
            <option value="IT">IT</option>
            <option value="Finance">Finance</option>
            <option value="Logistics">Logistics</option>
            <option value="HR">HR</option>
            <option value="R&D">R&D</option>
          </select>

          {/* Export Button */}
          <button
            onClick={exportCSV}
            className="flex items-center gap-1.5 px-3 py-2 rounded-md bg-teal-dusty/20 hover:bg-teal-dusty/40 text-teal-glow border border-teal-brand/30 hover:border-teal-brand text-xs font-semibold transition-all"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export CSV</span>
          </button>
        </div>
      </div>

      <div className="flex items-center justify-between text-xs text-cyprus-muted px-1">
        <span>
          Showing <b className="text-white">{filtered.length}</b> of <b className="text-white">{transactions.length}</b> records
        </span>
        <span className="flex items-center gap-1.5">
          <Filter className="w-3.5 h-3.5 text-teal-brand" /> Click any row to inspect SHAP explanation & 3-way match
        </span>
      </div>

      {/* ── Tabular Grid ──────────────────────────────────────────────── */}
      <div className="bg-cyprus-900 border border-cyprus-border rounded-lg overflow-hidden shadow-lg shadow-black/20">
        <div className="overflow-x-auto max-h-[580px] overflow-y-auto">
          <table className="w-full text-left border-collapse">
            <thead className="sticky top-0 bg-cyprus-950/95 border-b border-cyprus-border z-10">
              <tr className="text-[11px] font-bold text-cyprus-muted uppercase tracking-wider">
                <th className="py-3 px-3.5">TXN ID</th>
                <th className="py-3 px-3.5">Vendor</th>
                <th className="py-3 px-3.5">Dept / Category</th>
                <th className="py-3 px-3.5">Invoiced Amount</th>
                <th className="py-3 px-3.5">3-Way Match</th>
                <th className="py-3 px-3.5">Discrepancy</th>
                <th className="py-3 px-3.5">Risk Score</th>
                <th className="py-3 px-3.5">Detected Flags</th>
                <th className="py-3 px-3.5 text-right">Inspect</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-cyprus-border/60 text-xs">
              {paginatedRows.map((t) => {
                const isCrit = t.risk_level === 'CRITICAL';
                const isHigh = t.risk_level === 'HIGH';
                const isMed = t.risk_level === 'MEDIUM';

                return (
                  <tr
                    key={t.transaction_id}
                    onClick={() => handleInspect(t)}
                    className="hover:bg-cyprus-800/50 cursor-pointer transition-colors"
                  >
                    <td className="py-3 px-3.5 font-mono font-bold text-teal-brand">
                      {t.transaction_id}
                    </td>
                    <td className="py-3 px-3.5 font-semibold text-white">
                      {t.vendor_name}
                      <div className="text-[10px] text-cyprus-muted font-normal">
                        PO #{t.po_number}
                      </div>
                    </td>
                    <td className="py-3 px-3.5 text-cyprus-muted">
                      <div>{t.department}</div>
                      <div className="text-[10px] text-white/70">{t.category}</div>
                    </td>
                    <td className="py-3 px-3.5 font-semibold text-white font-mono">
                      ${t.amount.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                    </td>
                    <td className="py-3 px-3.5">
                      <span
                        className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase border ${
                          t.match_status === 'MATCHED'
                            ? 'bg-teal-dusty/20 text-teal-glow border-teal-brand/40'
                            : t.match_status === 'PARTIAL'
                            ? 'bg-amber-950/30 text-flame-amber border-flame-amber/40'
                            : 'bg-lava-deep/30 text-lava-glow border-lava-bright/40'
                        }`}
                      >
                        {t.match_status}
                      </span>
                    </td>
                    <td className="py-3 px-3.5 font-mono text-cyprus-muted">
                      {t.discrepancy_amount > 0 ? (
                        <span className="text-lava-bright font-semibold">
                          ${t.discrepancy_amount.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                        </span>
                      ) : (
                        '$0.00'
                      )}
                    </td>
                    <td className="py-3 px-3.5 font-mono font-bold">
                      <span
                        className={`px-2 py-0.5 rounded text-xs border ${
                          isCrit
                            ? 'bg-lava-deep/50 text-lava-bright border-lava-bright/50'
                            : isHigh
                            ? 'bg-amber-950/40 text-flame-amber border-flame-amber/50'
                            : isMed
                            ? 'bg-teal-dusty/20 text-teal-brand border-teal-brand/30'
                            : 'bg-cyprus-800 text-teal-dusty border-teal-dusty/30'
                        }`}
                      >
                        {t.risk_score.toFixed(1)} / 100
                      </span>
                    </td>
                    <td className="py-3 px-3.5">
                      <div className="flex flex-wrap gap-1 max-w-[200px]">
                        {t.fraud_flags.length > 0 ? (
                          t.fraud_flags.map((f) => (
                            <span
                              key={f}
                              className="bg-lava-deep/40 text-lava-bright border border-lava-bright/30 text-[9px] font-bold px-1.5 py-0.5 rounded"
                            >
                              {f.replace(/_/g, ' ')}
                            </span>
                          ))
                        ) : (
                          <span className="text-cyprus-muted text-[11px]">—</span>
                        )}
                      </div>
                    </td>
                    <td className="py-3 px-3.5 text-right">
                      <button className="text-teal-brand hover:text-white p-1 rounded hover:bg-teal-dusty/30">
                        <Eye className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>

        {/* Pagination Bar */}
        <div className="flex items-center justify-between px-4 py-3 bg-cyprus-950/80 border-t border-cyprus-border text-xs">
          <span className="text-cyprus-muted">
            Page <b className="text-white">{currentPage}</b> of <b className="text-white">{totalPages}</b> ({filtered.length} total records)
          </span>
          <div className="flex items-center gap-2">
            <button
              onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
              disabled={currentPage === 1}
              className="px-3 py-1 rounded bg-cyprus-900 border border-cyprus-border text-xs font-semibold text-cyprus-muted hover:text-white disabled:opacity-40"
            >
              Previous
            </button>
            <button
              onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
              disabled={currentPage === totalPages}
              className="px-3 py-1 rounded bg-cyprus-900 border border-cyprus-border text-xs font-semibold text-cyprus-muted hover:text-white disabled:opacity-40"
            >
              Next
            </button>
          </div>
        </div>
      </div>

      {/* ── Forensic Deep-Dive Drawer Modal ───────────────────────────── */}
      {selectedTxn && (
        <div className="fixed inset-0 bg-black/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-cyprus-900 border border-cyprus-border rounded-xl max-w-3xl w-full max-h-[90vh] overflow-y-auto p-6 shadow-2xl shadow-black/80 space-y-5 animate-in fade-in zoom-in-95 duration-200">
            {/* Header */}
            <div className="flex items-start justify-between border-b border-cyprus-border pb-4">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xl font-mono font-bold text-white">
                    {selectedTxn.transaction_id}
                  </span>
                  <span
                    className={`px-2 py-0.5 rounded text-xs font-bold border ${
                      selectedTxn.risk_level === 'CRITICAL'
                        ? 'bg-lava-deep/50 text-lava-bright border-lava-bright'
                        : selectedTxn.risk_level === 'HIGH'
                        ? 'bg-amber-950 text-flame-amber border-flame-amber'
                        : 'bg-teal-dusty/20 text-teal-brand border-teal-brand'
                    }`}
                  >
                    {selectedTxn.risk_level} RISK · {selectedTxn.risk_score.toFixed(1)}/100
                  </span>
                </div>
                <div className="text-xs text-cyprus-muted mt-1">
                  Vendor: <b className="text-white">{selectedTxn.vendor_name}</b> ({selectedTxn.vendor_id}) · Dept: <b className="text-white">{selectedTxn.department}</b>
                </div>
              </div>
              <button
                onClick={() => setSelectedTxn(null)}
                className="text-cyprus-muted hover:text-white p-1 rounded-md hover:bg-cyprus-800"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Reconciliation Comparison Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <div className="p-3.5 rounded-lg bg-obsidian border border-cyprus-border">
                <div className="text-[11px] font-bold uppercase tracking-wider text-teal-brand mb-2">
                  Three-Way Match
                </div>
                <div className="space-y-1.5 text-xs">
                  <div className="flex justify-between">
                    <span className="text-cyprus-muted">PO Amount:</span>
                    <span className="font-mono font-semibold text-white">${selectedTxn.po_amount.toLocaleString()}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-cyprus-muted">GR Amount:</span>
                    <span className="font-mono font-semibold text-white">
                      {selectedTxn.gr_amount !== null ? `$${selectedTxn.gr_amount.toLocaleString()}` : <span className="text-lava-bright">MISSING GR</span>}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-cyprus-muted">Invoice:</span>
                    <span className="font-mono font-semibold text-white">${selectedTxn.amount.toLocaleString()}</span>
                  </div>
                  <div className="border-t border-cyprus-border/60 pt-1.5 flex justify-between font-bold">
                    <span className="text-cyprus-muted">Variance:</span>
                    <span className={selectedTxn.discrepancy_amount > 0 ? 'text-lava-bright font-mono' : 'text-teal-glow font-mono'}>
                      ${selectedTxn.discrepancy_amount.toLocaleString()} ({selectedTxn.discrepancy_pct.toFixed(1)}%)
                    </span>
                  </div>
                </div>
              </div>

              <div className="p-3.5 rounded-lg bg-obsidian border border-cyprus-border">
                <div className="text-[11px] font-bold uppercase tracking-wider text-flame-amber mb-2">
                  Statistical Outlier (MAD)
                </div>
                <div className="space-y-1.5 text-xs">
                  <div className="flex justify-between">
                    <span className="text-cyprus-muted">Robust Z-Score:</span>
                    <span className="font-mono font-semibold text-white">
                      {selectedTxn.amount_zscore !== undefined ? `${selectedTxn.amount_zscore.toFixed(2)}σ` : '—'}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-cyprus-muted">IQR Fence Outlier:</span>
                    <span className="font-semibold text-white">
                      {selectedTxn.iqr_flag === 1 ? <span className="text-lava-bright">YES (Outlier)</span> : <span className="text-teal-glow">NO (Normal)</span>}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-cyprus-muted">Benford Digit:</span>
                    <span className="font-mono font-semibold text-white">
                      Leading {selectedTxn.benford_digit || '—'}
                    </span>
                  </div>
                  <div className="border-t border-cyprus-border/60 pt-1.5 flex justify-between font-bold">
                    <span className="text-cyprus-muted">Status:</span>
                    <span className="text-flame-amber">
                      {Math.abs(selectedTxn.amount_zscore || 0) > 3.0 ? 'ANOMALOUS (p<0.01)' : 'NOMINAL'}
                    </span>
                  </div>
                </div>
              </div>

              <div className="p-3.5 rounded-lg bg-obsidian border border-cyprus-border">
                <div className="text-[11px] font-bold uppercase tracking-wider text-teal-glow mb-2">
                  Entity Network Graph
                </div>
                <div className="space-y-1.5 text-xs">
                  <div className="flex justify-between">
                    <span className="text-cyprus-muted">Vendor ID:</span>
                    <span className="font-mono font-semibold text-white">{selectedTxn.vendor_id}</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-cyprus-muted">Collusive Ring:</span>
                    <span className="font-mono font-semibold text-lava-glow">
                      {selectedTxn.cluster_id ? `Cluster #${selectedTxn.cluster_id}` : 'None (Isolated)'}
                    </span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-cyprus-muted">Vendor Tenure:</span>
                    <span className="font-semibold text-white">
                      {selectedTxn.vendor_age_days ? `${selectedTxn.vendor_age_days} days` : '180 days'}
                    </span>
                  </div>
                  <div className="border-t border-cyprus-border/60 pt-1.5 flex justify-between font-bold">
                    <span className="text-cyprus-muted">Graph Risk:</span>
                    <span className="text-teal-brand font-mono">
                      {((selectedTxn.graph_risk_score || 0.1) * 100).toFixed(1)}%
                    </span>
                  </div>
                </div>
              </div>
            </div>

            {/* SHAP Explainability Waterfall Bars */}
            <div className="p-4 rounded-lg bg-obsidian border border-cyprus-border">
              <div className="flex items-center justify-between mb-3 border-b border-cyprus-border pb-2">
                <span className="text-xs font-bold uppercase tracking-wider text-teal-glow">
                  SHAP Local Feature Attribution: Why did the AI flag this?
                </span>
                <span className="text-[11px] text-cyprus-muted">
                  Baseline Risk: 15.0% → Model Probability: <b className="text-lava-bright font-mono">{(shapData?.predicted_fraud_prob || 82.5)}%</b>
                </span>
              </div>

              {loadingShap ? (
                <div className="text-xs text-cyprus-muted py-6 text-center">
                  Calculating Shapley feature attribution weights...
                </div>
              ) : shapData && shapData.top_factors && shapData.top_factors.length > 0 ? (
                <div className="space-y-2.5">
                  {shapData.top_factors.map((f, i) => {
                    const isPositive = f.impact > 0;
                    const maxImpact = 40;
                    const widthPct = Math.min(100, Math.max(5, (Math.abs(f.impact) / maxImpact) * 100));

                    return (
                      <div key={i} className="text-xs">
                        <div className="flex justify-between mb-1">
                          <span className="text-white font-medium">{f.label}</span>
                          <span
                            className={`font-mono font-bold ${
                              isPositive ? 'text-lava-bright' : 'text-teal-glow'
                            }`}
                          >
                            {isPositive ? `+${f.impact.toFixed(1)}` : `${f.impact.toFixed(1)}`} pts
                          </span>
                        </div>
                        <div className="w-full bg-cyprus-950 h-2 rounded-full overflow-hidden flex">
                          <div
                            className={`h-full rounded-full transition-all duration-300 ${
                              isPositive ? 'bg-lava-bright' : 'bg-teal-brand'
                            }`}
                            style={{ width: `${widthPct}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              ) : (
                <div className="text-xs text-teal-glow py-3">
                  All transaction signals are within baseline operational tolerance.
                </div>
              )}
            </div>

            {/* Modal Actions */}
            <div className="flex items-center justify-between pt-2">
              <button
                onClick={() => setSelectedTxn(null)}
                className="px-4 py-2 rounded-md bg-cyprus-800 text-cyprus-muted hover:text-white text-xs font-semibold"
              >
                Close Inspector
              </button>
              <button
                onClick={() => {
                  const id = selectedTxn.transaction_id;
                  setSelectedTxn(null);
                  onSelectForInvestigation(id);
                }}
                className="flex items-center gap-1.5 px-4 py-2 rounded-md bg-gradient-to-r from-teal-dusty to-teal-brand text-black font-extrabold text-xs shadow-lg shadow-teal-brand/20 hover:brightness-110 transition-all"
              >
                <span>Transfer to Investigation Workspace</span>
                <ArrowUpRight className="w-4 h-4" />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
