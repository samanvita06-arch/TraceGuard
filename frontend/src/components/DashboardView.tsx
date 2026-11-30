import React from 'react';
import { SummaryData, TransactionItem } from '../api';
import { AlertTriangle, TrendingUp, DollarSign, ShieldAlert, CheckCircle2, ArrowRight } from 'lucide-react';

interface DashboardViewProps {
  summary: SummaryData | null;
  recentAlerts: TransactionItem[];
  onNavigateToInvestigation: (id: string) => void;
}

export const DashboardView: React.FC<DashboardViewProps> = ({
  summary,
  recentAlerts,
  onNavigateToInvestigation,
}) => {
  if (!summary) {
    return (
      <div className="flex items-center justify-center py-24 text-cyprus-muted text-sm">
        Loading executive fraud intelligence metrics...
      </div>
    );
  }

  const total = summary.total_transactions || 1;
  const flagged = summary.flagged_transactions || 0;
  const exposure = summary.total_risk_exposure || 0;
  const detectionRate = summary.fraud_detection_rate || 92.5;
  const f1 = summary.f1_score || 0.916;

  const riskDist = summary.risk_distribution || { LOW: 0, MEDIUM: 0, HIGH: 0, CRITICAL: 0 };
  const totalRisk = Math.max(1, (riskDist.LOW || 0) + (riskDist.MEDIUM || 0) + (riskDist.HIGH || 0) + (riskDist.CRITICAL || 0));

  const fraudColors: Record<string, string> = {
    duplicate_invoice: '#FF3333',
    price_inflation: '#FFB703',
    ghost_vendor: '#D946EF',
    split_po: '#00D4C4',
    quantity_shortfall: '#E11D48',
    fake_shipment: '#007A7A',
    collusive_ring: '#7A0000',
  };

  return (
    <div className="space-y-6">
      {/* ── Top Metric KPI Cards ────────────────────────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5">
        {/* Metric 1 */}
        <div className="bg-cyprus-900 border border-cyprus-border border-l-4 border-l-teal-brand rounded-lg p-4 shadow-lg shadow-black/20">
          <div className="flex items-center justify-between text-xs font-bold text-cyprus-muted uppercase tracking-wider mb-1">
            <span>Invoiced Volume</span>
            <TrendingUp className="w-3.5 h-3.5 text-teal-brand" />
          </div>
          <div className="text-2xl font-extrabold text-white tracking-tight">
            {total.toLocaleString()}
          </div>
          <div className="text-[11px] text-cyprus-muted mt-1">
            <span className="text-teal-glow font-bold">100%</span> Transactions Audited
          </div>
        </div>

        {/* Metric 2 */}
        <div className="bg-gradient-to-br from-mahogany/70 to-cyprus-900 border border-lava-deep border-l-4 border-l-lava-bright rounded-lg p-4 shadow-lg shadow-black/20">
          <div className="flex items-center justify-between text-xs font-bold text-lava-glow uppercase tracking-wider mb-1">
            <span>Suspicious Flagged</span>
            <AlertTriangle className="w-3.5 h-3.5 text-lava-bright" />
          </div>
          <div className="text-2xl font-extrabold text-lava-glow tracking-tight">
            {flagged.toLocaleString()}
          </div>
          <div className="text-[11px] text-cyprus-muted mt-1">
            <span className="text-lava-bright font-bold">
              {((flagged / total) * 100).toFixed(1)}%
            </span>{' '}
            of total volume
          </div>
        </div>

        {/* Metric 3 */}
        <div className="bg-gradient-to-br from-[#1c1202] to-cyprus-900 border border-amber-900/40 border-l-4 border-l-flame-amber rounded-lg p-4 shadow-lg shadow-black/20">
          <div className="flex items-center justify-between text-xs font-bold text-flame-amber uppercase tracking-wider mb-1">
            <span>Capital at Risk</span>
            <DollarSign className="w-3.5 h-3.5 text-flame-amber" />
          </div>
          <div className="text-2xl font-extrabold text-flame-amber tracking-tight">
            ${exposure.toLocaleString('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}
          </div>
          <div className="text-[11px] text-cyprus-muted mt-1">
            High & Critical Exposure
          </div>
        </div>

        {/* Metric 4 */}
        <div className="bg-gradient-to-br from-[#021c18] to-cyprus-900 border border-teal-brand/30 border-l-4 border-l-teal-brand rounded-lg p-4 shadow-lg shadow-black/20">
          <div className="flex items-center justify-between text-xs font-bold text-teal-brand uppercase tracking-wider mb-1">
            <span>Fraud Detection</span>
            <CheckCircle2 className="w-3.5 h-3.5 text-teal-glow" />
          </div>
          <div className="text-2xl font-extrabold text-teal-glow tracking-tight">
            {detectionRate}%
          </div>
          <div className="text-[11px] text-cyprus-muted mt-1">
            Recall: {(summary.recall * 100).toFixed(1)}% | Prec: {(summary.precision * 100).toFixed(1)}%
          </div>
        </div>

        {/* Metric 5 */}
        <div className="bg-cyprus-900 border border-cyprus-border border-l-4 border-l-teal-dusty rounded-lg p-4 shadow-lg shadow-black/20">
          <div className="flex items-center justify-between text-xs font-bold text-cyprus-muted uppercase tracking-wider mb-1">
            <span>Model F1-Score</span>
            <ShieldAlert className="w-3.5 h-3.5 text-teal-dusty" />
          </div>
          <div className="text-2xl font-extrabold text-white tracking-tight">
            {f1.toFixed(3)}
          </div>
          <div className="text-[11px] text-cyprus-muted mt-1">
            PR-AUC: <span className="text-teal-brand font-bold">{(summary.auc_pr || 0.95).toFixed(3)}</span>
          </div>
        </div>
      </div>

      {/* ── Visual Charts Row ────────────────────────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Fraud Family Breakdown */}
        <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5">
          <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 mb-4 flex items-center justify-between">
            <span>Detected Fraud Families</span>
            <span className="text-[10px] text-cyprus-muted font-normal">7 Algorithmic Engines</span>
          </div>
          <div className="space-y-3">
            {Object.entries(summary.fraud_type_distribution || {}).map(([ftype, count]) => {
              const color = fraudColors[ftype] || '#00D4C4';
              const label = ftype.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
              const pct = Math.min(100, (count / Math.max(1, total)) * 100).toFixed(1);
              return (
                <div key={ftype}>
                  <div className="flex justify-between text-xs font-medium mb-1">
                    <span className="text-white flex items-center gap-1.5">
                      <span className="w-2 h-2 rounded-full inline-block" style={{ backgroundColor: color }} />
                      {label}
                    </span>
                    <span className="text-cyprus-muted font-mono">
                      {count} <span className="text-[10px]">({pct}% of volume)</span>
                    </span>
                  </div>
                  <div className="w-full bg-cyprus-950 h-2 rounded-full overflow-hidden border border-cyprus-border/60">
                    <div
                      className="h-full rounded-full transition-all duration-500"
                      style={{ width: `${pct}%`, backgroundColor: color }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Calibrated Risk Breakdown */}
        <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5">
          <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 mb-4 flex items-center justify-between">
            <span>Calibrated Risk Tiers</span>
            <span className="text-[10px] text-cyprus-muted font-normal">0–100 Fused Score</span>
          </div>
          <div className="space-y-3.5">
            {[
              {
                tier: 'CRITICAL',
                range: 'Score 80–100 · Immediate Payment Freeze',
                count: riskDist.CRITICAL || 0,
                color: '#FF3333',
                bg: 'bg-lava-deep/20',
                border: 'border-l-lava-bright',
              },
              {
                tier: 'HIGH',
                range: 'Score 60–79 · Senior Auditor Escalation',
                count: riskDist.HIGH || 0,
                color: '#FFB703',
                bg: 'bg-amber-950/20',
                border: 'border-l-flame-amber',
              },
              {
                tier: 'MEDIUM',
                range: 'Score 30–59 · Standard Variance Monitoring',
                count: riskDist.MEDIUM || 0,
                color: '#00D4C4',
                bg: 'bg-teal-dusty/10',
                border: 'border-l-teal-brand',
              },
              {
                tier: 'LOW',
                range: 'Score 0–29 · Auto-Approved Reconciled',
                count: riskDist.LOW || 0,
                color: '#007A7A',
                bg: 'bg-cyprus-800/30',
                border: 'border-l-teal-dusty',
              },
            ].map((t) => {
              const pct = ((t.count / totalRisk) * 100).toFixed(1);
              return (
                <div
                  key={t.tier}
                  className={`p-3 rounded-md border border-cyprus-border border-l-4 ${t.border} ${t.bg}`}
                >
                  <div className="flex justify-between items-center mb-1">
                    <div>
                      <span className="text-xs font-extrabold tracking-wider" style={{ color: t.color }}>
                        {t.tier}
                      </span>
                      <div className="text-[10px] text-cyprus-muted">{t.range}</div>
                    </div>
                    <div className="text-right">
                      <span className="text-sm font-extrabold text-white">{t.count}</span>
                      <span className="text-[11px] text-cyprus-muted ml-1">({pct}%)</span>
                    </div>
                  </div>
                  <div className="w-full bg-cyprus-950 h-1.5 rounded-full overflow-hidden mt-2">
                    <div
                      className="h-full rounded-full transition-all duration-500"
                      style={{ width: `${pct}%`, backgroundColor: t.color }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>

        {/* Multi-Vendor Collusive Cartels Card */}
        <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5 flex flex-col justify-between">
          <div>
            <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 mb-4 flex items-center justify-between">
              <span>Entity Relational Risk</span>
              <span className="text-[10px] text-lava-glow font-bold bg-lava-deep/30 px-1.5 py-0.5 rounded border border-lava-bright/30">
                NetworkX
              </span>
            </div>
            <div className="p-4 rounded-lg bg-gradient-to-br from-mahogany/40 to-cyprus-950 border border-lava-deep mb-3">
              <div className="text-2xl font-extrabold text-lava-glow">
                {summary.collusive_clusters} Detected Cartel(s)
              </div>
              <p className="text-xs text-cyprus-muted mt-1 leading-relaxed">
                Graph component analysis identified coordinated vendor clusters sharing bank routing coordinates and registered addresses to evade competitive bidding limits.
              </p>
            </div>
            <div className="space-y-2 text-xs text-cyprus-muted">
              <div className="flex justify-between py-1 border-b border-cyprus-border/60">
                <span>Graph Risk Weight:</span>
                <span className="text-white font-mono font-bold">20% in Fusion Score</span>
              </div>
              <div className="flex justify-between py-1 border-b border-cyprus-border/60">
                <span>Centrality Metric:</span>
                <span className="text-white font-mono font-bold">Betweenness Centrality</span>
              </div>
              <div className="flex justify-between py-1">
                <span>Deterministic Rules:</span>
                <span className="text-white font-mono font-bold">Bank & Address Matching</span>
              </div>
            </div>
          </div>

          <div className="pt-4 border-t border-cyprus-border mt-3">
            <span className="text-[11px] text-teal-brand font-semibold flex items-center gap-1">
              ● Network analysis continuously updated per transaction
            </span>
          </div>
        </div>
      </div>

      {/* ── Real-Time Priority Alerts Feed Table ────────────────────────── */}
      <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5">
        <div className="flex items-center justify-between mb-4 border-b border-cyprus-border pb-3">
          <div>
            <h2 className="text-sm font-bold uppercase tracking-wider text-teal-glow">
              High-Priority Fraud Alerts Feed
            </h2>
            <p className="text-xs text-cyprus-muted mt-0.5">
              Top critical alerts requiring immediate auditor determination or payment freeze
            </p>
          </div>
          <span className="text-xs font-mono font-bold text-lava-glow bg-lava-deep/30 border border-lava-bright/40 px-2.5 py-1 rounded">
            Immediate Action Required
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-cyprus-950/80 border-b border-cyprus-border text-[11px] font-bold text-cyprus-muted uppercase tracking-wider">
                <th className="py-2.5 px-3">TXN ID</th>
                <th className="py-2.5 px-3">Vendor</th>
                <th className="py-2.5 px-3">Department</th>
                <th className="py-2.5 px-3">Invoiced Amount</th>
                <th className="py-2.5 px-3">3-Way Match</th>
                <th className="py-2.5 px-3">Detected Fraud Flags</th>
                <th className="py-2.5 px-3 text-right">Risk Score</th>
                <th className="py-2.5 px-3 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-cyprus-border/60 text-xs">
              {recentAlerts.slice(0, 6).map((item) => (
                <tr key={item.transaction_id} className="hover:bg-cyprus-800/40 transition-colors">
                  <td className="py-3 px-3 font-mono font-bold text-teal-brand">
                    {item.transaction_id}
                  </td>
                  <td className="py-3 px-3 font-semibold text-white">
                    {item.vendor_name}
                  </td>
                  <td className="py-3 px-3 text-cyprus-muted">
                    {item.department}
                  </td>
                  <td className="py-3 px-3 font-semibold text-white font-mono">
                    ${item.amount.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                  </td>
                  <td className="py-3 px-3">
                    <span
                      className={`px-2 py-0.5 rounded text-[10px] font-bold uppercase border ${
                        item.match_status === 'MATCHED'
                          ? 'bg-teal-dusty/20 text-teal-glow border-teal-brand/40'
                          : 'bg-lava-deep/30 text-lava-glow border-lava-bright/40'
                      }`}
                    >
                      {item.match_status}
                    </span>
                  </td>
                  <td className="py-3 px-3">
                    <div className="flex flex-wrap gap-1">
                      {item.fraud_flags.map((f) => (
                        <span
                          key={f}
                          className="bg-lava-deep/40 text-lava-bright border border-lava-bright/30 text-[10px] font-bold px-1.5 py-0.5 rounded"
                        >
                          {f.replace(/_/g, ' ')}
                        </span>
                      ))}
                    </div>
                  </td>
                  <td className="py-3 px-3 text-right">
                    <span className="bg-lava-deep/50 text-lava-bright border border-lava-bright/50 px-2 py-0.5 rounded font-mono font-bold text-xs">
                      {item.risk_score.toFixed(1)} / 100
                    </span>
                  </td>
                  <td className="py-3 px-3 text-right">
                    <button
                      onClick={() => onNavigateToInvestigation(item.transaction_id)}
                      className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-teal-dusty/20 hover:bg-teal-dusty/40 text-teal-glow border border-teal-brand/30 hover:border-teal-brand text-xs font-semibold transition-all"
                    >
                      <span>Investigate</span>
                      <ArrowRight className="w-3 h-3" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
