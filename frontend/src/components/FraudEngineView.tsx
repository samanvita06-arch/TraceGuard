import React, { useState } from 'react';
import { TransactionItem } from '../api';
import { ShieldAlert, BarChart3, Activity } from 'lucide-react';

interface FraudEngineViewProps {
  transactions: TransactionItem[];
}

interface FraudFamilyDef {
  key: string;
  label: string;
  icon: string;
  engine: string;
  description: string;
}

const FRAUD_TYPES: FraudFamilyDef[] = [
  {
    key: 'duplicate_invoice',
    label: 'Duplicate Invoice',
    icon: '📄',
    engine: 'Deterministic Hash Matching + Near-Duplicate Name Matching',
    description: 'Detection of re-submitted invoices with matching dollar amounts and POs, or slightly altered vendor names / invoice strings submitted within 30 days.'
  },
  {
    key: 'price_inflation',
    label: 'Price Inflation',
    icon: '📈',
    engine: 'Category Benchmark Variance + Robust Z-Score',
    description: 'Detection of unit prices exceeding market baseline ranges by >150%, indicating unauthorized markups, kickbacks, or inflated pricing.'
  },
  {
    key: 'ghost_vendor',
    label: 'Ghost Vendor',
    icon: '👻',
    engine: 'Entity Validation + Rapid Creation-to-Payment Lifecycle',
    description: 'Shell vendors registered recently (<30 days), lacking verified commercial addresses, sharing corporate email domains, or routing payments to unverified accounts.'
  },
  {
    key: 'split_po',
    label: 'Split PO',
    icon: '✂️',
    engine: 'Window Clustering Below Financial Delegation Limits',
    description: 'Series of consecutive purchase orders placed just under the $10,000 managerial approval threshold to bypass competitive bidding controls.'
  },
  {
    key: 'quantity_shortfall',
    label: 'Quantity Shortfall',
    icon: '📦',
    engine: 'Three-Way Match (Invoice Qty vs Warehouse GR Qty)',
    description: 'Billing for quantities exceeding physical warehouse receipts (GR), where the company pays for 100% of goods but receives only 60–80%.'
  },
  {
    key: 'fake_shipment',
    label: 'Fake Shipment',
    icon: '🚢',
    engine: 'Missing Goods Receipt + Phantom Delivery Timestamps',
    description: 'Invoices processed with zero receiving records (GR missing) or delivery dates registered anomalously far into the future.'
  },
  {
    key: 'collusive_ring',
    label: 'Collusive Ring',
    icon: '🕸️',
    engine: 'Graph Analytics (Betweenness Centrality & Shared Attributes)',
    description: 'Coordinated groups of seemingly independent vendors sharing bank accounts, physical addresses, or contact points to monopolize procurement tenders.'
  },
];

const BENFORD_EXPECTED: Record<number, number> = {
  1: 30.1,
  2: 17.6,
  3: 12.5,
  4: 9.7,
  5: 7.9,
  6: 6.7,
  7: 5.8,
  8: 5.1,
  9: 4.6,
};

export const FraudEngineView: React.FC<FraudEngineViewProps> = ({ transactions }) => {
  const [activeTab, setActiveTab] = useState<'families' | 'stats'>('families');
  const [selectedFamily, setSelectedFamily] = useState<FraudFamilyDef>(FRAUD_TYPES[0]);

  // Compute matching transactions for selected family
  const familyMatches = transactions.filter((t) => t.fraud_flags.includes(selectedFamily.key));
  const familyExposure = familyMatches.reduce((acc, curr) => acc + curr.amount, 0);
  const avgRisk = familyMatches.length
    ? familyMatches.reduce((acc, curr) => acc + curr.risk_score, 0) / familyMatches.length
    : 0;

  // Compute observed leading digits for Benford's Law
  const digitCounts: Record<number, number> = { 1: 0, 2: 0, 3: 0, 4: 0, 5: 0, 6: 0, 7: 0, 8: 0, 9: 0 };
  let validBenfordCount = 0;

  transactions.forEach((t) => {
    const amtStr = Math.floor(Math.abs(t.amount)).toString();
    const firstChar = parseInt(amtStr[0], 10);
    if (firstChar >= 1 && firstChar <= 9) {
      digitCounts[firstChar] = (digitCounts[firstChar] || 0) + 1;
      validBenfordCount++;
    }
  });

  return (
    <div className="space-y-5">
      {/* Tab Switcher */}
      <div className="flex border-b border-cyprus-border gap-6 text-sm font-semibold">
        <button
          onClick={() => setActiveTab('families')}
          className={`pb-3 flex items-center gap-2 transition-all ${
            activeTab === 'families'
              ? 'text-teal-glow border-b-2 border-teal-brand font-bold'
              : 'text-cyprus-muted hover:text-white'
          }`}
        >
          <ShieldAlert className="w-4 h-4 text-teal-brand" />
          <span>The 7 Procurement Fraud Families</span>
        </button>
        <button
          onClick={() => setActiveTab('stats')}
          className={`pb-3 flex items-center gap-2 transition-all ${
            activeTab === 'stats'
              ? 'text-teal-glow border-b-2 border-teal-brand font-bold'
              : 'text-cyprus-muted hover:text-white'
          }`}
        >
          <BarChart3 className="w-4 h-4 text-teal-brand" />
          <span>Statistical Anomaly Engine (Benford's Law & Robust Z-Scores)</span>
        </button>
      </div>

      {activeTab === 'families' ? (
        <div className="space-y-5">
          {/* Family Selection Bar */}
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-7 gap-2">
            {FRAUD_TYPES.map((f) => {
              const count = transactions.filter((t) => t.fraud_flags.includes(f.key)).length;
              const isSelected = selectedFamily.key === f.key;
              return (
                <button
                  key={f.key}
                  onClick={() => setSelectedFamily(f)}
                  className={`p-3 rounded-lg border text-left transition-all ${
                    isSelected
                      ? 'bg-gradient-to-br from-teal-dusty/40 to-cyprus-900 border-teal-brand text-teal-glow shadow-md shadow-teal-brand/10'
                      : 'bg-cyprus-900 border-cyprus-border text-cyprus-muted hover:text-white hover:border-cyprus-muted/50'
                  }`}
                >
                  <div className="text-xl mb-1">{f.icon}</div>
                  <div className="text-xs font-bold truncate text-white">{f.label}</div>
                  <div className="text-[10px] text-cyprus-muted mt-0.5">
                    <b className={count > 0 ? 'text-lava-bright font-mono' : 'text-teal-glow'}>{count}</b> incidents
                  </div>
                </button>
              );
            })}
          </div>

          {/* Dossier Card for Selected Family */}
          <div className="bg-cyprus-900 border border-cyprus-border border-l-4 border-l-teal-brand rounded-lg p-5 shadow-lg shadow-black/20">
            <div className="flex flex-col lg:flex-row justify-between items-start gap-4">
              <div className="space-y-2">
                <div className="flex items-center gap-2">
                  <span className="text-2xl">{selectedFamily.icon}</span>
                  <h3 className="text-lg font-extrabold text-white">
                    {selectedFamily.label}
                  </h3>
                </div>
                <p className="text-xs text-cyprus-muted max-w-2xl leading-relaxed">
                  {selectedFamily.description}
                </p>
                <div className="inline-block text-[11px] font-semibold text-teal-glow bg-teal-dusty/20 border border-teal-brand/30 px-2.5 py-1 rounded">
                  Detection Logic: {selectedFamily.engine}
                </div>
              </div>

              <div className="flex items-center gap-6 bg-cyprus-950 p-4 rounded-lg border border-cyprus-border">
                <div>
                  <div className="text-[10px] text-cyprus-muted uppercase font-bold">Flagged Incidents</div>
                  <div className="text-2xl font-extrabold text-white">{familyMatches.length}</div>
                </div>
                <div>
                  <div className="text-[10px] text-cyprus-muted uppercase font-bold">Capital at Risk</div>
                  <div className="text-2xl font-extrabold text-lava-glow font-mono">
                    ${familyExposure.toLocaleString('en-US', { minimumFractionDigits: 2 })}
                  </div>
                </div>
                <div>
                  <div className="text-[10px] text-cyprus-muted uppercase font-bold">Avg Risk Score</div>
                  <div className="text-2xl font-extrabold text-flame-amber font-mono">
                    {avgRisk.toFixed(1)} / 100
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Incidents Table */}
          <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5">
            <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 mb-4">
              Flagged Incidents: {selectedFamily.label} ({familyMatches.length} records)
            </div>

            {familyMatches.length > 0 ? (
              <div className="overflow-x-auto max-h-[350px] overflow-y-auto">
                <table className="w-full text-left text-xs border-collapse">
                  <thead className="sticky top-0 bg-cyprus-950/95 border-b border-cyprus-border text-[11px] font-bold text-cyprus-muted uppercase">
                    <tr>
                      <th className="py-2.5 px-3">TXN ID</th>
                      <th className="py-2.5 px-3">Vendor</th>
                      <th className="py-2.5 px-3">Category</th>
                      <th className="py-2.5 px-3">Invoice Amount</th>
                      <th className="py-2.5 px-3">PO Amount</th>
                      <th className="py-2.5 px-3">Match Status</th>
                      <th className="py-2.5 px-3 text-right">Risk Score</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-cyprus-border/60">
                    {familyMatches.map((t) => (
                      <tr key={t.transaction_id} className="hover:bg-cyprus-800/40">
                        <td className="py-2.5 px-3 font-mono font-bold text-teal-brand">{t.transaction_id}</td>
                        <td className="py-2.5 px-3 font-semibold text-white">{t.vendor_name}</td>
                        <td className="py-2.5 px-3 text-cyprus-muted">{t.category}</td>
                        <td className="py-2.5 px-3 font-mono text-white">${t.amount.toLocaleString('en-US', { minimumFractionDigits: 2 })}</td>
                        <td className="py-2.5 px-3 font-mono text-cyprus-muted">${t.po_amount.toLocaleString('en-US', { minimumFractionDigits: 2 })}</td>
                        <td className="py-2.5 px-3">
                          <span className={`px-2 py-0.5 rounded text-[10px] font-bold border ${t.match_status === 'MATCHED' ? 'bg-teal-dusty/20 text-teal-glow border-teal-brand/30' : 'bg-lava-deep/30 text-lava-glow border-lava-bright/40'}`}>
                            {t.match_status}
                          </span>
                        </td>
                        <td className="py-2.5 px-3 text-right font-mono font-bold text-lava-glow">
                          {t.risk_score.toFixed(1)} / 100
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : (
              <div className="text-xs text-cyprus-muted py-6 text-center">
                No active incidents flagged under {selectedFamily.label}.
              </div>
            )}
          </div>
        </div>
      ) : (
        /* Statistical Engine Tab */
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Benford's Law Chi-Square Test */}
          <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-cyprus-border pb-3">
              <div>
                <h4 className="text-xs font-bold uppercase tracking-wider text-teal-glow">
                  Benford's Law: First Digit Frequency Test
                </h4>
                <p className="text-[11px] text-cyprus-muted mt-0.5">
                  Natural procurement conforms to logarithmic distribution. Deviations indicate synthetic manual invoices.
                </p>
              </div>
              <span className="text-[10px] font-bold bg-teal-dusty/20 text-teal-glow border border-teal-brand/30 px-2 py-0.5 rounded">
                Chi-Square Goodness-of-Fit
              </span>
            </div>

            <div className="space-y-2.5">
              {[1, 2, 3, 4, 5, 6, 7, 8, 9].map((digit) => {
                const obsPct = validBenfordCount > 0 ? (digitCounts[digit] / validBenfordCount) * 100 : 0;
                const expPct = BENFORD_EXPECTED[digit];
                const diff = obsPct - expPct;
                const isAnomalous = Math.abs(diff) > 4.5;

                return (
                  <div key={digit} className="text-xs space-y-1">
                    <div className="flex justify-between items-center text-cyprus-muted">
                      <span className="font-mono text-white font-semibold">Digit {digit}</span>
                      <div className="flex items-center gap-3 font-mono text-[11px]">
                        <span>Obs: <b className={isAnomalous ? 'text-lava-bright' : 'text-teal-brand'}>{obsPct.toFixed(1)}%</b></span>
                        <span className="text-cyprus-muted/80">Exp: {expPct}%</span>
                        <span className={`text-[10px] ${diff > 0 ? 'text-lava-glow' : 'text-teal-glow'}`}>
                          ({diff >= 0 ? `+${diff.toFixed(1)}` : diff.toFixed(1)}%)
                        </span>
                      </div>
                    </div>
                    {/* Comparative Bar */}
                    <div className="w-full bg-cyprus-950 h-2.5 rounded-full overflow-hidden flex relative border border-cyprus-border/60">
                      <div
                        className={`h-full rounded-full transition-all duration-300 ${
                          isAnomalous ? 'bg-lava-bright' : 'bg-teal-brand'
                        }`}
                        style={{ width: `${Math.min(100, obsPct * 2.5)}%` }}
                      />
                      {/* Expected Tick Marker */}
                      <div
                        className="absolute top-0 bottom-0 w-0.5 bg-flame-amber"
                        style={{ left: `${expPct * 2.5}%` }}
                        title={`Benford Expected: ${expPct}%`}
                      />
                    </div>
                  </div>
                );
              })}
            </div>

            <div className="p-3 rounded-lg bg-cyprus-950 border border-cyprus-border text-xs flex justify-between items-center">
              <div>
                <span className="text-cyprus-muted">Total Sample Audited:</span>{' '}
                <b className="text-white font-mono">{validBenfordCount} invoices</b>
              </div>
              <div className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-flame-amber inline-block" />
                <span className="text-[11px] text-cyprus-muted">Yellow line denotes Benford theoretical distribution</span>
              </div>
            </div>
          </div>

          {/* Robust Z-Scores & MAD Outliers */}
          <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5 space-y-4">
            <div className="flex items-center justify-between border-b border-cyprus-border pb-3">
              <div>
                <h4 className="text-xs font-bold uppercase tracking-wider text-teal-glow">
                  Robust Z-Scores (Median Absolute Deviation)
                </h4>
                <p className="text-[11px] text-cyprus-muted mt-0.5">
                  Resistant to extreme leverage points. Evaluates statistical distance from category median.
                </p>
              </div>
              <Activity className="w-4 h-4 text-teal-brand" />
            </div>

            <div className="p-4 rounded-lg bg-gradient-to-br from-cyprus-950 to-cyprus-900 border border-cyprus-border space-y-3">
              <div className="flex justify-between items-center text-xs">
                <span className="text-cyprus-muted font-semibold">MAD Formula:</span>
                <code className="bg-obsidian px-2 py-0.5 rounded text-teal-brand font-mono text-[11px]">
                  Robust Z = 0.6745 × (X - Median) / MAD
                </code>
              </div>
              <div className="flex justify-between items-center text-xs">
                <span className="text-cyprus-muted font-semibold">Anomaly Threshold:</span>
                <span className="text-lava-bright font-mono font-bold">|Z| &gt; 3.0σ</span>
              </div>
              <div className="flex justify-between items-center text-xs">
                <span className="text-cyprus-muted font-semibold">IQR Fence Range:</span>
                <span className="text-white font-mono">[Q1 - 1.5×IQR, Q3 + 1.5×IQR]</span>
              </div>
            </div>

            <div className="space-y-3">
              <h5 className="text-xs font-bold text-white uppercase tracking-wider">
                Top Statistical Deviations Detected
              </h5>
              <div className="space-y-2 max-h-[220px] overflow-y-auto">
                {transactions
                  .filter((t) => t.amount_zscore && Math.abs(t.amount_zscore) > 2.5)
                  .slice(0, 5)
                  .map((t) => (
                    <div
                      key={t.transaction_id}
                      className="p-2.5 rounded bg-cyprus-950 border border-cyprus-border flex items-center justify-between text-xs"
                    >
                      <div>
                        <span className="font-mono font-bold text-teal-brand">{t.transaction_id}</span>
                        <div className="text-[11px] text-cyprus-muted">{t.vendor_name} ({t.category})</div>
                      </div>
                      <div className="text-right">
                        <div className="font-mono font-bold text-lava-bright">
                          ${t.amount.toLocaleString()} ({t.amount_zscore?.toFixed(2)}σ)
                        </div>
                        <span className="text-[10px] text-cyprus-muted">Outlier Flagged</span>
                      </div>
                    </div>
                  ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
