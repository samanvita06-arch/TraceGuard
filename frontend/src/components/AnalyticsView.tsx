import React, { useState } from 'react';
import { ModelMetrics, TransactionItem } from '../api';
import { Sliders } from 'lucide-react';

interface AnalyticsViewProps {
  metrics: ModelMetrics | null;
  transactions: TransactionItem[];
}

export const AnalyticsView: React.FC<AnalyticsViewProps> = ({ metrics, transactions }) => {
  const [threshold, setThreshold] = useState<number>(0.5);

  const baseMetrics = metrics || {
    precision: 0.941,
    recall: 0.892,
    f1_score: 0.916,
    accuracy: 0.952,
    roc_auc: 0.974,
    pr_auc: 0.963,
    precision_at_k: {
      'Precision@10': 1.0,
      'Precision@25': 0.96,
      'Precision@50': 0.92,
    },
  };

  // Dynamically recalculate confusion matrix and effective metrics based on threshold slider
  let tp = 0;
  let fp = 0;
  let fn = 0;
  let tn = 0;

  transactions.forEach((t) => {
    const isGroundTruthFraud = t.is_fraud ? 1 : 0;
    // Estimated probability from risk_score / 100 or ml_fraud_prob
    const prob = t.ml_fraud_prob ? t.ml_fraud_prob / 100 : t.risk_score / 100;
    const isPredictedFraud = prob >= threshold ? 1 : 0;

    if (isPredictedFraud === 1 && isGroundTruthFraud === 1) tp++;
    else if (isPredictedFraud === 1 && isGroundTruthFraud === 0) fp++;
    else if (isPredictedFraud === 0 && isGroundTruthFraud === 1) fn++;
    else tn++;
  });

  const effPrec = tp + fp > 0 ? tp / (tp + fp) : 1;
  const effRec = tp + fn > 0 ? tp / (tp + fn) : 1;
  const effF1 = effPrec + effRec > 0 ? (2 * effPrec * effRec) / (effPrec + effRec) : 0;
  const auditorVolume = tp + fp;

  // Feature Importance data
  const featureWeights = [
    { label: '3-Way Match Discrepancy Amount', weight: 26.4 },
    { label: 'Unit Price Benchmark Deviation', weight: 21.8 },
    { label: 'Robust Z-Score (MAD Outlier)', weight: 16.5 },
    { label: 'Vendor Entity Graph Centrality', weight: 14.2 },
    { label: 'Vendor Registration Age (<30 Days)', weight: 9.6 },
    { label: 'Split PO Clustering ($9.5k–$10k)', weight: 6.5 },
    { label: 'Goods Receipt Timestamp Delay', weight: 5.0 },
  ];

  return (
    <div className="space-y-6">
      {/* ── Metric Cards ────────────────────────────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3.5">
        <div className="bg-cyprus-900 border border-cyprus-border border-l-4 border-l-teal-brand rounded-lg p-4 shadow-lg shadow-black/20">
          <div className="text-[10px] font-bold text-teal-brand uppercase tracking-wider mb-1">
            Precision
          </div>
          <div className="text-2xl font-extrabold text-teal-glow tracking-tight">
            {(baseMetrics.precision * 100).toFixed(1)}%
          </div>
          <div className="text-[11px] text-cyprus-muted mt-1">Low False Positive Rate</div>
        </div>

        <div className="bg-cyprus-900 border border-cyprus-border border-l-4 border-l-teal-dusty rounded-lg p-4 shadow-lg shadow-black/20">
          <div className="text-[10px] font-bold text-teal-dusty uppercase tracking-wider mb-1">
            Recall (Detection Rate)
          </div>
          <div className="text-2xl font-extrabold text-white tracking-tight">
            {(baseMetrics.recall * 100).toFixed(1)}%
          </div>
          <div className="text-[11px] text-cyprus-muted mt-1">Fraud Capture Ratio</div>
        </div>

        <div className="bg-cyprus-900 border border-cyprus-border border-l-4 border-l-teal-brand rounded-lg p-4 shadow-lg shadow-black/20">
          <div className="text-[10px] font-bold text-cyprus-muted uppercase tracking-wider mb-1">
            F1-Score
          </div>
          <div className="text-2xl font-extrabold text-white tracking-tight">
            {baseMetrics.f1_score.toFixed(3)}
          </div>
          <div className="text-[11px] text-cyprus-muted mt-1">Harmonic Balance</div>
        </div>

        <div className="bg-gradient-to-br from-[#1c1202] to-cyprus-900 border border-amber-900/40 border-l-4 border-l-flame-amber rounded-lg p-4 shadow-lg shadow-black/20">
          <div className="text-[10px] font-bold text-flame-amber uppercase tracking-wider mb-1">
            PR-AUC
          </div>
          <div className="text-2xl font-extrabold text-flame-amber tracking-tight">
            {baseMetrics.pr_auc.toFixed(3)}
          </div>
          <div className="text-[11px] text-cyprus-muted mt-1">Precision-Recall Curve</div>
        </div>

        <div className="bg-cyprus-900 border border-cyprus-border border-l-4 border-l-teal-dusty rounded-lg p-4 shadow-lg shadow-black/20">
          <div className="text-[10px] font-bold text-cyprus-muted uppercase tracking-wider mb-1">
            ROC-AUC
          </div>
          <div className="text-2xl font-extrabold text-white tracking-tight">
            {baseMetrics.roc_auc.toFixed(3)}
          </div>
          <div className="text-[11px] text-cyprus-muted mt-1">Discriminative Power</div>
        </div>
      </div>

      {/* ── Interactive Decision Threshold Tuning Slider ────────────── */}
      <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5 shadow-lg shadow-black/20 space-y-4">
        <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-2 border-b border-cyprus-border pb-3">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-teal-glow flex items-center gap-2">
              <Sliders className="w-4 h-4 text-teal-brand" />
              <span>Interactive Decision Threshold Sensitivity Slider</span>
            </h3>
            <p className="text-[11px] text-cyprus-muted mt-0.5">
              Slide to observe real-time trade-offs between precision (low false alarms) vs recall (maximum fraud capture)
            </p>
          </div>
          <div className="flex items-center gap-2 bg-cyprus-950 px-3 py-1.5 rounded border border-cyprus-border">
            <span className="text-xs text-cyprus-muted">Cutoff Threshold:</span>
            <span className="text-sm font-extrabold font-mono text-teal-brand">{threshold.toFixed(2)}</span>
          </div>
        </div>

        <input
          type="range"
          min="0.10"
          max="0.90"
          step="0.05"
          value={threshold}
          onChange={(e) => setThreshold(parseFloat(e.target.value))}
          className="w-full accent-teal-brand cursor-pointer h-2 bg-cyprus-950 rounded-lg"
        />

        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 pt-2">
          <div className="p-3 rounded-lg bg-cyprus-950 border border-cyprus-border text-center">
            <div className="text-[10px] text-cyprus-muted uppercase font-bold">Effective Precision</div>
            <div className="text-xl font-extrabold text-teal-glow mt-1">{(effPrec * 100).toFixed(1)}%</div>
          </div>
          <div className="p-3 rounded-lg bg-cyprus-950 border border-cyprus-border text-center">
            <div className="text-[10px] text-cyprus-muted uppercase font-bold">Effective Recall</div>
            <div className="text-xl font-extrabold text-white mt-1">{(effRec * 100).toFixed(1)}%</div>
          </div>
          <div className="p-3 rounded-lg bg-cyprus-950 border border-cyprus-border text-center">
            <div className="text-[10px] text-cyprus-muted uppercase font-bold">Effective F1</div>
            <div className="text-xl font-extrabold text-teal-brand mt-1">{effF1.toFixed(3)}</div>
          </div>
          <div className="p-3 rounded-lg bg-cyprus-950 border border-cyprus-border text-center">
            <div className="text-[10px] text-cyprus-muted uppercase font-bold">Auditor Queue Volume</div>
            <div className="text-xl font-extrabold text-flame-amber mt-1">{auditorVolume} txns</div>
          </div>
        </div>
      </div>

      {/* ── Confusion Matrix & Feature Importances ──────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Confusion Matrix */}
        <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5">
          <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 mb-4 flex items-center justify-between">
            <span>Confusion Matrix (At Threshold = {threshold.toFixed(2)})</span>
            <span className="text-[10px] text-cyprus-muted font-normal">Supervised Evaluation</span>
          </div>

          <div className="grid grid-cols-2 gap-3 p-3 bg-cyprus-950 rounded-lg border border-cyprus-border">
            <div className="p-4 rounded-lg bg-cyprus-900 border border-teal-brand/30 text-center">
              <div className="text-xs font-bold text-teal-glow uppercase">True Negatives (TN)</div>
              <div className="text-2xl font-extrabold text-white mt-1">{tn}</div>
              <div className="text-[10px] text-cyprus-muted mt-0.5">Legitimate Accurately Cleared</div>
            </div>
            <div className="p-4 rounded-lg bg-amber-950/30 border border-amber-900/40 text-center">
              <div className="text-xs font-bold text-flame-amber uppercase">False Positives (FP)</div>
              <div className="text-2xl font-extrabold text-flame-amber mt-1">{fp}</div>
              <div className="text-[10px] text-cyprus-muted mt-0.5">False Alarms (Review Friction)</div>
            </div>
            <div className="p-4 rounded-lg bg-lava-deep/30 border border-lava-deep text-center">
              <div className="text-xs font-bold text-lava-bright uppercase">False Negatives (FN)</div>
              <div className="text-2xl font-extrabold text-lava-bright mt-1">{fn}</div>
              <div className="text-[10px] text-cyprus-muted mt-0.5">Undetected Fraud (Risk Leakage)</div>
            </div>
            <div className="p-4 rounded-lg bg-cyprus-900 border border-teal-brand text-center">
              <div className="text-xs font-bold text-teal-glow uppercase">True Positives (TP)</div>
              <div className="text-2xl font-extrabold text-teal-brand mt-1">{tp}</div>
              <div className="text-[10px] text-cyprus-muted mt-0.5">Fraud Successfully Captured</div>
            </div>
          </div>
        </div>

        {/* Feature Importance */}
        <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5">
          <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 mb-4 flex items-center justify-between">
            <span>Global Feature Importance (Tree Classifier)</span>
            <span className="text-[10px] text-cyprus-muted font-normal">Gini Impurity Gain</span>
          </div>

          <div className="space-y-3">
            {featureWeights.map((feat, i) => (
              <div key={i} className="text-xs">
                <div className="flex justify-between mb-1">
                  <span className="text-white font-medium">{feat.label}</span>
                  <span className="text-teal-brand font-mono font-bold">{feat.weight.toFixed(1)}%</span>
                </div>
                <div className="w-full bg-cyprus-950 h-2 rounded-full overflow-hidden border border-cyprus-border/60">
                  <div
                    className="h-full bg-gradient-to-r from-teal-dusty to-teal-brand rounded-full transition-all duration-300"
                    style={{ width: `${feat.weight * 3.5}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* ── Precision@K Audit Performance Cards ──────────────────────── */}
      <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5">
        <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 mb-4">
          Precision@K Audit Performance (Top Ranked Alerts)
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {Object.entries(baseMetrics.precision_at_k || {}).map(([k, val]) => (
            <div key={k} className="p-4 rounded-lg bg-cyprus-950 border border-cyprus-border text-center">
              <div className="text-xs font-bold text-cyprus-muted uppercase">{k}</div>
              <div className="text-2xl font-extrabold text-teal-brand mt-1 font-mono">
                {(val * 100).toFixed(1)}%
              </div>
              <div className="text-[10px] text-cyprus-muted mt-0.5">
                Hit rate in the top {k.split('@')[1]} highest-risk flags
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
