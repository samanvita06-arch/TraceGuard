import React, { useState } from 'react';
import { TransactionItem, InvestigationItem, postInvestigation } from '../api';
import { Printer, CheckCircle, Send, UserCheck, AlertTriangle } from 'lucide-react';

interface InvestigationViewProps {
  transactions: TransactionItem[];
  investigations: InvestigationItem[];
  preselectedId?: string;
  onRefreshInvestigations: () => void;
}

export const InvestigationView: React.FC<InvestigationViewProps> = ({
  transactions,
  investigations,
  preselectedId,
  onRefreshInvestigations,
}) => {
  // Flagged cases sorted by risk descending
  const flagged = transactions
    .filter((t) => t.risk_score >= 40)
    .sort((a, b) => b.risk_score - a.risk_score);

  const initialId =
    preselectedId || (flagged.length > 0 ? flagged[0].transaction_id : transactions[0]?.transaction_id || '');

  const [selectedId, setSelectedId] = useState<string>(initialId);
  const [decision, setDecision] = useState<string>('CONFIRM_FRAUD');
  const [auditor, setAuditor] = useState<string>('Senior Auditor A. Rao (ID #AU-882)');
  const [notes, setNotes] = useState<string>('Cross-checked PO and warehouse receiving logs. Discrepancy confirmed unauthorized.');
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const activeTxn = transactions.find((t) => t.transaction_id === selectedId) || flagged[0] || transactions[0];

  const handleSubmitDecision = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!activeTxn) return;

    setSubmitting(true);
    try {
      await postInvestigation({
        transaction_id: activeTxn.transaction_id,
        decision,
        auditor,
        notes,
      });
      setToastMessage(`Formal audit determination committed for ${activeTxn.transaction_id}!`);
      onRefreshInvestigations();
      setTimeout(() => setToastMessage(null), 4000);
    } catch {
      alert('Failed to save audit decision');
    } finally {
      setSubmitting(false);
    }
  };

  const handlePrintPDF = () => {
    window.print();
  };

  if (!activeTxn) {
    return (
      <div className="flex items-center justify-center py-24 text-cyprus-muted text-sm">
        No case dossiers available for investigation.
      </div>
    );
  }

  const isCrit = activeTxn.risk_level === 'CRITICAL';
  const isHigh = activeTxn.risk_level === 'HIGH';
  const riskColor = isCrit ? '#FF3333' : isHigh ? '#FFB703' : '#00D4C4';

  return (
    <div className="space-y-6">
      {/* ── Case Dossier Selector & Print Bar ──────────────────────────── */}
      <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-4 flex flex-col md:flex-row items-center justify-between gap-4 no-print">
        <div className="flex items-center gap-3 w-full md:w-auto flex-1">
          <label className="text-xs font-bold uppercase text-cyprus-muted whitespace-nowrap">
            Select Case Dossier:
          </label>
          <select
            value={activeTxn.transaction_id}
            onChange={(e) => setSelectedId(e.target.value)}
            className="w-full md:max-w-md bg-obsidian border border-cyprus-border rounded-md px-3 py-2 text-xs text-white font-mono focus:border-teal-brand focus:outline-none"
          >
            {flagged.map((t) => (
              <option key={t.transaction_id} value={t.transaction_id}>
                {t.transaction_id} — {t.vendor_name} (Risk: {t.risk_score.toFixed(1)}/100 · {t.risk_level})
              </option>
            ))}
          </select>
        </div>

        <button
          onClick={handlePrintPDF}
          className="flex items-center gap-2 px-4 py-2 rounded-md bg-teal-dusty/20 hover:bg-teal-dusty/40 text-teal-glow border border-teal-brand/40 hover:border-teal-brand text-xs font-extrabold shadow-md shadow-teal-brand/10 transition-all whitespace-nowrap"
        >
          <Printer className="w-4 h-4 text-teal-brand" />
          <span>Export Formal Audit PDF Report</span>
        </button>
      </div>

      {toastMessage && (
        <div className="p-3 bg-teal-dusty/20 border border-teal-brand text-teal-glow text-xs rounded-md font-semibold flex items-center gap-2 no-print">
          <CheckCircle className="w-4 h-4 text-teal-brand" />
          <span>{toastMessage}</span>
        </div>
      )}

      {/* ── Printable Formal Case Docket Container ─────────────────────── */}
      <div className="print-area space-y-6">
        {/* Formal Dossier Header Banner */}
        <div
          className="bg-cyprus-900 border border-cyprus-border rounded-lg p-6 relative overflow-hidden"
          style={{ borderLeftColor: riskColor, borderLeftWidth: '5px' }}
        >
          <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-3 mb-2">
                <span className="text-2xl font-extrabold font-mono text-white tracking-tight">
                  {activeTxn.transaction_id}
                </span>
                <span
                  className="px-2.5 py-1 rounded text-xs font-extrabold uppercase border"
                  style={{
                    backgroundColor: `${riskColor}22`,
                    color: riskColor,
                    borderColor: `${riskColor}66`,
                  }}
                >
                  {activeTxn.risk_level} RISK
                </span>
                {activeTxn.fraud_flags.map((f) => (
                  <span
                    key={f}
                    className="bg-lava-deep/50 text-lava-bright border border-lava-bright/40 text-[10px] font-bold px-2 py-0.5 rounded"
                  >
                    {f.replace(/_/g, ' ').toUpperCase()}
                  </span>
                ))}
              </div>
              <div className="text-xs text-cyprus-muted space-x-2">
                <span>
                  Vendor: <b className="text-white">{activeTxn.vendor_name}</b> ({activeTxn.vendor_id})
                </span>
                <span>•</span>
                <span>
                  Dept: <b className="text-white">{activeTxn.department}</b>
                </span>
                <span>•</span>
                <span>
                  Invoiced: <b className="text-white">${activeTxn.amount.toLocaleString('en-US', { minimumFractionDigits: 2 })}</b>
                </span>
              </div>
            </div>

            <div className="text-left md:text-right">
              <div className="text-[10px] uppercase font-bold text-cyprus-muted tracking-wider">
                Calibrated Risk Score
              </div>
              <div className="text-4xl font-extrabold tracking-tight" style={{ color: riskColor }}>
                {activeTxn.risk_score.toFixed(1)}
                <span className="text-xs text-cyprus-muted font-normal ml-1">/ 100</span>
              </div>
            </div>
          </div>
        </div>

        {/* 3-Way Match Verification & Evidentiary Findings */}
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Table */}
          <div className="lg:col-span-2 bg-cyprus-900 border border-cyprus-border rounded-lg p-5">
            <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 mb-4 flex items-center justify-between">
              <span>Three-Way Match Verification Audit</span>
              <span className="text-[11px] text-cyprus-muted font-normal">PO ↔ GR ↔ Invoice</span>
            </div>

            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="bg-cyprus-950/80 border-b border-cyprus-border text-[11px] font-bold text-cyprus-muted uppercase">
                    <th className="py-2.5 px-3">Document</th>
                    <th className="py-2.5 px-3">Reference #</th>
                    <th className="py-2.5 px-3">Amount</th>
                    <th className="py-2.5 px-3">Status</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-cyprus-border/60">
                  <tr>
                    <td className="py-3 px-3 font-semibold text-white">Purchase Order (PO)</td>
                    <td className="py-3 px-3 font-mono text-teal-brand">{activeTxn.po_number || '—'}</td>
                    <td className="py-3 px-3 font-mono text-white">${activeTxn.po_amount.toLocaleString('en-US', { minimumFractionDigits: 2 })}</td>
                    <td className="py-3 px-3">
                      <span className="text-teal-glow font-bold">Authorized</span>
                    </td>
                  </tr>
                  <tr>
                    <td className="py-3 px-3 font-semibold text-white">Goods Receipt (GR)</td>
                    <td className="py-3 px-3 font-mono text-teal-brand">{activeTxn.gr_number || <span className="text-lava-bright">NONE</span>}</td>
                    <td className="py-3 px-3 font-mono text-white">
                      {activeTxn.gr_amount !== null ? `$${activeTxn.gr_amount.toLocaleString('en-US', { minimumFractionDigits: 2 })}` : <span className="text-lava-bright font-bold">MISSING GR</span>}
                    </td>
                    <td className="py-3 px-3">
                      <span className={activeTxn.gr_amount !== null ? 'text-teal-glow font-bold' : 'text-lava-bright font-bold'}>
                        {activeTxn.gr_amount !== null ? 'Warehouse Verified' : 'Unconfirmed'}
                      </span>
                    </td>
                  </tr>
                  <tr>
                    <td className="py-3 px-3 font-semibold text-white">Vendor Invoice</td>
                    <td className="py-3 px-3 font-mono text-teal-brand">{activeTxn.invoice_number || '—'}</td>
                    <td className="py-3 px-3 font-mono text-white">${activeTxn.amount.toLocaleString('en-US', { minimumFractionDigits: 2 })}</td>
                    <td className="py-3 px-3">
                      <span className="text-flame-amber font-bold">Payment Claimed</span>
                    </td>
                  </tr>
                  <tr className="bg-cyprus-950 font-bold">
                    <td className="py-3 px-3 text-white" colSpan={2}>
                      Discrepancy Variance
                    </td>
                    <td className="py-3 px-3 font-mono" style={{ color: activeTxn.discrepancy_amount > 0 ? '#FF3333' : '#00E5D4' }}>
                      ${activeTxn.discrepancy_amount.toLocaleString('en-US', { minimumFractionDigits: 2 })} ({activeTxn.discrepancy_pct.toFixed(1)}%)
                    </td>
                    <td className="py-3 px-3 uppercase" style={{ color: activeTxn.discrepancy_amount > 0 ? '#FF3333' : '#00E5D4' }}>
                      {activeTxn.match_status}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          {/* Evidentiary Checklist */}
          <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5">
            <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 mb-4">
              Evidentiary Findings & Indicators
            </div>

            <div className="space-y-2.5">
              {activeTxn.fraud_flags.length > 0 ? (
                activeTxn.fraud_flags.map((flag, idx) => (
                  <div
                    key={idx}
                    className="p-3 rounded bg-cyprus-950 border border-cyprus-border text-xs flex items-start gap-2.5"
                  >
                    <AlertTriangle className="w-4 h-4 text-lava-bright shrink-0 mt-0.5" />
                    <div>
                      <div className="font-bold text-white capitalize">{flag.replace(/_/g, ' ')} Pattern</div>
                      <div className="text-[11px] text-cyprus-muted mt-0.5">
                        Exceeds automated safety boundaries. Verified through algorithmic heuristics and SHAP attribution.
                      </div>
                    </div>
                  </div>
                ))
              ) : (
                <div className="p-3 rounded bg-cyprus-950 border border-cyprus-border text-xs text-teal-glow flex items-center gap-2">
                  <CheckCircle className="w-4 h-4 text-teal-brand shrink-0" />
                  <span>Standard transaction within normal procurement tolerances.</span>
                </div>
              )}
            </div>
          </div>
        </div>

        {/* ── Auditor Formal Decision Form ────────────────────────────── */}
        <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5 no-print">
          <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 mb-4 flex items-center gap-2">
            <UserCheck className="w-4 h-4 text-teal-brand" />
            <span>Formal Auditor Determination & Action</span>
          </div>

          <form onSubmit={handleSubmitDecision} className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-xs font-semibold text-cyprus-muted mb-1">
                  Determination Action:
                </label>
                <select
                  value={decision}
                  onChange={(e) => setDecision(e.target.value)}
                  className="w-full bg-obsidian border border-cyprus-border rounded-md px-3 py-2 text-xs text-white focus:border-teal-brand focus:outline-none"
                >
                  <option value="CONFIRM_FRAUD">🚨 Confirm Fraud — Freeze Payment & Initiate Recovery</option>
                  <option value="CLEAR_FALSE_POSITIVE">✅ Clear Case — Validated Operational Variance (False Alarm)</option>
                  <option value="ESCALATE_LEGAL">⚖️ Escalate — Transfer Case to Legal & Corporate Audit</option>
                  <option value="REQUEST_VENDOR_DOCS">📄 Request Documentation — Place Temporary Hold on Invoice</option>
                </select>
              </div>

              <div>
                <label className="block text-xs font-semibold text-cyprus-muted mb-1">
                  Auditor Name / Badge ID:
                </label>
                <input
                  type="text"
                  value={auditor}
                  onChange={(e) => setAuditor(e.target.value)}
                  className="w-full bg-obsidian border border-cyprus-border rounded-md px-3 py-2 text-xs text-white focus:border-teal-brand focus:outline-none"
                />
              </div>
            </div>

            <div>
              <label className="block text-xs font-semibold text-cyprus-muted mb-1">
                Auditor Justification & Evidence Review Notes:
              </label>
              <textarea
                value={notes}
                onChange={(e) => setNotes(e.target.value)}
                rows={3}
                className="w-full bg-obsidian border border-cyprus-border rounded-md p-3 text-xs text-white focus:border-teal-brand focus:outline-none placeholder-cyprus-muted"
                placeholder="Document verification steps, warehouse contact checks, rationale..."
              />
            </div>

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={submitting}
                className="flex items-center gap-2 px-5 py-2.5 rounded-md bg-gradient-to-r from-teal-dusty to-teal-brand hover:brightness-110 text-black font-extrabold text-xs shadow-lg shadow-teal-brand/20 transition-all"
              >
                <Send className="w-3.5 h-3.5" />
                <span>{submitting ? 'Logging Decision...' : 'Commit Formal Audit Determination'}</span>
              </button>
            </div>
          </form>
        </div>

        {/* ── Persistent Decision History Log ─────────────────────────── */}
        <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5">
          <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 mb-4 flex items-center justify-between">
            <span>Case Decision Audit Trail Log</span>
            <span className="text-[10px] text-cyprus-muted font-normal">Stored in SQLite `audit_decisions`</span>
          </div>

          {investigations.length > 0 ? (
            <div className="overflow-x-auto max-h-[220px] overflow-y-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead className="sticky top-0 bg-cyprus-950/95 border-b border-cyprus-border text-[11px] font-bold text-cyprus-muted uppercase">
                  <tr>
                    <th className="py-2.5 px-3">Timestamp</th>
                    <th className="py-2.5 px-3">TXN ID</th>
                    <th className="py-2.5 px-3">Auditor</th>
                    <th className="py-2.5 px-3">Action Taken</th>
                    <th className="py-2.5 px-3">Investigation Notes</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-cyprus-border/60">
                  {investigations.map((item, i) => (
                    <tr key={i} className="hover:bg-cyprus-800/40">
                      <td className="py-2.5 px-3 font-mono text-cyprus-muted">
                        {item.timestamp ? item.timestamp.slice(0, 19).replace('T', ' ') : '—'}
                      </td>
                      <td className="py-2.5 px-3 font-mono font-bold text-teal-brand">{item.transaction_id}</td>
                      <td className="py-2.5 px-3 font-semibold text-white">{item.auditor}</td>
                      <td className="py-2.5 px-3">
                        <span className="bg-cyprus-950 text-teal-glow border border-cyprus-border text-[10px] font-bold px-2 py-0.5 rounded">
                          {item.decision}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 text-cyprus-muted max-w-xs truncate">{item.notes}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <div className="text-xs text-cyprus-muted py-4 text-center">
              No formal auditor decisions recorded yet. Submit a determination above to log to the audit trail.
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
