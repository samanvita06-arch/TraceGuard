import React, { useState, useEffect } from 'react';
import { postWhatIf, WhatIfResponse } from '../api';
import { Sparkles, Sliders } from 'lucide-react';

export const WhatIfSimulatorView: React.FC = () => {
  const [amount, setAmount] = useState<number>(38500);
  const [poAmount, setPoAmount] = useState<number>(25000);
  const [unitPrice, setUnitPrice] = useState<number>(385);
  const [quantity] = useState<number>(100);
  const [category] = useState<string>('IT Equipment');
  const [department] = useState<string>('IT');
  const [vendorAgeDays, setVendorAgeDays] = useState<number>(18);
  const [hasGR, setHasGR] = useState<boolean>(true);
  const [grAmount, setGrAmount] = useState<number>(25000);

  const [result, setResult] = useState<WhatIfResponse | null>(null);

  useEffect(() => {
    let active = true;
    const runSimulation = async () => {
      try {
        const res = await postWhatIf({
          amount,
          unit_price: unitPrice,
          quantity,
          category,
          department,
          vendor_age_days: vendorAgeDays,
          po_amount: poAmount,
          gr_amount: hasGR ? grAmount : null,
          is_new_vendor: vendorAgeDays < 30,
        });
        if (active) setResult(res);
      } catch {
        // fallback
      }
    };

    const timer = setTimeout(runSimulation, 250);
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [amount, poAmount, unitPrice, quantity, category, department, vendorAgeDays, hasGR, grAmount]);

  const riskColor =
    result?.risk_level === 'CRITICAL'
      ? '#FF3333'
      : result?.risk_level === 'HIGH'
      ? '#FFB703'
      : result?.risk_level === 'MEDIUM'
      ? '#00D4C4'
      : '#007A7A';

  return (
    <div className="space-y-6">
      {/* Intro Banner */}
      <div className="bg-gradient-to-r from-teal-dusty/30 via-cyprus-900 to-cyprus-950 border border-teal-brand/30 rounded-lg p-5">
        <div className="flex items-center gap-3 mb-1">
          <Sparkles className="w-5 h-5 text-teal-brand" />
          <h2 className="text-base font-extrabold text-white">
            Interactive "What-If" Counterfactual Forensic Simulator
          </h2>
        </div>
        <p className="text-xs text-cyprus-muted max-w-3xl leading-relaxed">
          Manipulate transactional parameters (invoice amounts, unit prices, vendor ages, and goods receipt statuses) to observe in real time how the calibrated risk fusion engine and SHAP attribution weights respond dynamically.
        </p>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* ── Left Column: Interactive Auditor Sliders ───────────────── */}
        <div className="lg:col-span-7 bg-cyprus-900 border border-cyprus-border rounded-lg p-5 space-y-5">
          <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 flex items-center justify-between">
            <span className="flex items-center gap-2">
              <Sliders className="w-4 h-4 text-teal-brand" />
              <span>Counterfactual Parameter Controls</span>
            </span>
            <span className="text-[10px] text-cyprus-muted">Real-Time Evaluation</span>
          </div>

          {/* Invoiced Amount Slider */}
          <div className="space-y-1.5">
            <div className="flex justify-between text-xs font-semibold">
              <span className="text-cyprus-muted">Invoiced Dollar Amount:</span>
              <span className="font-mono text-white font-bold">${amount.toLocaleString()}</span>
            </div>
            <input
              type="range"
              min="1000"
              max="80000"
              step="500"
              value={amount}
              onChange={(e) => setAmount(parseInt(e.target.value, 10))}
              className="w-full accent-teal-brand cursor-pointer h-2 bg-cyprus-950 rounded-lg"
            />
            <div className="flex justify-between text-[10px] text-cyprus-muted/60">
              <span>$1,000 (Low)</span>
              <span>$9,800 (Split Threshold)</span>
              <span>$80,000 (Extreme Outlier)</span>
            </div>
          </div>

          {/* Unit Price Slider */}
          <div className="space-y-1.5">
            <div className="flex justify-between text-xs font-semibold">
              <span className="text-cyprus-muted">Billed Unit Price:</span>
              <span className="font-mono text-white font-bold">${unitPrice} / unit</span>
            </div>
            <input
              type="range"
              min="50"
              max="1500"
              step="25"
              value={unitPrice}
              onChange={(e) => setUnitPrice(parseInt(e.target.value, 10))}
              className="w-full accent-teal-brand cursor-pointer h-2 bg-cyprus-950 rounded-lg"
            />
            <div className="flex justify-between text-[10px] text-cyprus-muted/60">
              <span>$50 (Normal)</span>
              <span>$500 (Category Ceiling)</span>
              <span>$1,500 (300% Inflation)</span>
            </div>
          </div>

          {/* PO Authorized Amount */}
          <div className="space-y-1.5">
            <div className="flex justify-between text-xs font-semibold">
              <span className="text-cyprus-muted">Purchase Order (PO) Authorized:</span>
              <span className="font-mono text-white font-bold">${poAmount.toLocaleString()}</span>
            </div>
            <input
              type="range"
              min="1000"
              max="80000"
              step="500"
              value={poAmount}
              onChange={(e) => setPoAmount(parseInt(e.target.value, 10))}
              className="w-full accent-teal-brand cursor-pointer h-2 bg-cyprus-950 rounded-lg"
            />
          </div>

          {/* Vendor Age Slider */}
          <div className="space-y-1.5">
            <div className="flex justify-between text-xs font-semibold">
              <span className="text-cyprus-muted">Vendor Registration Tenure:</span>
              <span className="font-mono text-white font-bold">
                {vendorAgeDays} days {vendorAgeDays < 30 ? <span className="text-lava-bright font-bold">(NEW SHELL RISK)</span> : '(ESTABLISHED)'}
              </span>
            </div>
            <input
              type="range"
              min="1"
              max="365"
              step="5"
              value={vendorAgeDays}
              onChange={(e) => setVendorAgeDays(parseInt(e.target.value, 10))}
              className="w-full accent-teal-brand cursor-pointer h-2 bg-cyprus-950 rounded-lg"
            />
          </div>

          {/* Goods Receipt Toggle */}
          <div className="p-3.5 rounded-lg bg-cyprus-950 border border-cyprus-border flex items-center justify-between">
            <div>
              <div className="text-xs font-bold text-white">Physical Goods Receipt (GR) Present?</div>
              <div className="text-[11px] text-cyprus-muted">
                Uncheck to simulate payment claimed with missing warehouse receipt (Fake Shipment)
              </div>
            </div>
            <label className="relative inline-flex items-center cursor-pointer">
              <input
                type="checkbox"
                checked={hasGR}
                onChange={(e) => setHasGR(e.target.checked)}
                className="sr-only peer"
              />
              <div className="w-11 h-6 bg-cyprus-800 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-teal-brand"></div>
            </label>
          </div>

          {/* Quick Presets */}
          <div className="pt-2">
            <div className="text-[11px] font-bold uppercase text-cyprus-muted mb-2">One-Click Forensic Scenarios:</div>
            <div className="flex flex-wrap gap-2">
              <button
                onClick={() => {
                  setAmount(9850);
                  setPoAmount(9850);
                  setUnitPrice(120);
                  setVendorAgeDays(120);
                  setHasGR(true);
                }}
                className="px-2.5 py-1 rounded bg-cyprus-800 hover:bg-cyprus-700 text-teal-glow text-xs border border-cyprus-border"
              >
                ✂️ Split PO Evasion ($9,850)
              </button>
              <button
                onClick={() => {
                  setAmount(45000);
                  setPoAmount(15000);
                  setUnitPrice(950);
                  setVendorAgeDays(250);
                  setHasGR(true);
                }}
                className="px-2.5 py-1 rounded bg-cyprus-800 hover:bg-cyprus-700 text-flame-amber text-xs border border-cyprus-border"
              >
                📈 Price Inflation + PO Mismatch
              </button>
              <button
                onClick={() => {
                  setAmount(32000);
                  setPoAmount(32000);
                  setUnitPrice(250);
                  setVendorAgeDays(12);
                  setHasGR(false);
                }}
                className="px-2.5 py-1 rounded bg-cyprus-800 hover:bg-cyprus-700 text-lava-bright text-xs border border-cyprus-border"
              >
                👻 Ghost Vendor + Fake Shipment
              </button>
              <button
                onClick={() => {
                  setAmount(12000);
                  setPoAmount(12000);
                  setUnitPrice(150);
                  setVendorAgeDays(240);
                  setHasGR(true);
                  setGrAmount(12000);
                }}
                className="px-2.5 py-1 rounded bg-cyprus-800 hover:bg-cyprus-700 text-teal-brand text-xs border border-cyprus-border"
              >
                ✅ Legitimate Reconciled
              </button>
            </div>
          </div>
        </div>

        {/* ── Right Column: Dynamic Live Risk & SHAP Response ────────── */}
        <div className="lg:col-span-5 space-y-5">
          {/* Real-time Calibrated Score Box */}
          <div
            className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5 shadow-lg shadow-black/20 text-center relative overflow-hidden"
            style={{ borderTopColor: riskColor, borderTopWidth: '4px' }}
          >
            <div className="text-[10px] text-cyprus-muted uppercase font-bold tracking-wider mb-1">
              Simulated Calibrated Risk Score
            </div>
            <div className="text-5xl font-extrabold tracking-tight my-2 font-mono" style={{ color: riskColor }}>
              {result ? result.risk_score.toFixed(1) : '—'}
              <span className="text-sm text-cyprus-muted font-normal ml-1">/ 100</span>
            </div>
            <div className="inline-block px-3 py-1 rounded text-xs font-bold uppercase tracking-wider border mb-3" style={{ backgroundColor: `${riskColor}22`, color: riskColor, borderColor: `${riskColor}55` }}>
              {result ? `${result.risk_level} RISK TIER` : 'CALCULATING...'}
            </div>

            <div className="grid grid-cols-3 gap-2 pt-3 border-t border-cyprus-border/60 text-xs">
              <div className="p-2 rounded bg-cyprus-950">
                <div className="text-[10px] text-cyprus-muted">ML Fraud Prob</div>
                <div className="font-mono font-bold text-white mt-0.5">{result?.ml_fraud_prob || 0}%</div>
              </div>
              <div className="p-2 rounded bg-cyprus-950">
                <div className="text-[10px] text-cyprus-muted">Reconciliation</div>
                <div className="font-mono font-bold text-teal-glow mt-0.5">{result?.match_status || '—'}</div>
              </div>
              <div className="p-2 rounded bg-cyprus-950">
                <div className="text-[10px] text-cyprus-muted">Z-Score (MAD)</div>
                <div className="font-mono font-bold text-white mt-0.5">{result?.amount_zscore ? `${result.amount_zscore}σ` : '—'}</div>
              </div>
            </div>
          </div>

          {/* Dynamic SHAP Waterfall Feedback */}
          <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5 shadow-lg shadow-black/20 space-y-3">
            <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2 flex items-center justify-between">
              <span>Dynamic SHAP Feature Explanations</span>
              <span className="text-[10px] text-cyprus-muted">Why did the score change?</span>
            </div>

            <div className="space-y-3">
              {result?.top_factors?.map((f, idx) => {
                const isPositive = f.impact > 0;
                return (
                  <div key={idx} className="text-xs">
                    <div className="flex justify-between items-center mb-1">
                      <span className="text-white font-medium">{f.label}</span>
                      <span className={`font-mono font-bold ${isPositive ? 'text-lava-bright' : 'text-teal-glow'}`}>
                        {isPositive ? `+${f.impact.toFixed(1)}` : `${f.impact.toFixed(1)}`} pts
                      </span>
                    </div>
                    <div className="w-full bg-cyprus-950 h-2 rounded-full overflow-hidden flex">
                      <div
                        className={`h-full rounded-full transition-all duration-300 ${
                          isPositive ? 'bg-lava-bright' : 'bg-teal-brand'
                        }`}
                        style={{ width: `${Math.min(100, Math.abs(f.impact) * 2.8)}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
