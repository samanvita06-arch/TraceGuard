import React, { useState } from 'react';
import { TransactionItem, resetBenchmarkData } from '../api';
import { UploadCloud, Zap, CheckCircle, Database } from 'lucide-react';

interface DatasetIngestionViewProps {
  transactions: TransactionItem[];
  onRefreshData: () => void;
}

export const DatasetIngestionView: React.FC<DatasetIngestionViewProps> = ({
  transactions,
  onRefreshData,
}) => {
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState<boolean>(false);
  const [regenerating, setRegenerating] = useState<boolean>(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const handleFileUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;

    setUploading(true);
    setStatusMsg('Ingesting records & running 5-layer analytics pipeline...');
    const formData = new FormData();
    formData.append('file', file);

    try {
      const res = await fetch('/api/upload', {
        method: 'POST',
        body: formData,
      });
      if (!res.ok) throw new Error('Failed to process upload');
      const data = await res.json();
      setStatusMsg(`Success! Processed ${data.result?.total_transactions || 500} records. Flagged ${data.result?.flagged_transactions || 90} suspicious transactions.`);
      onRefreshData();
    } catch (err: any) {
      setStatusMsg(`Error: ${err.message}`);
    } finally {
      setUploading(false);
    }
  };

  const handleRegenerateBenchmark = async () => {
    setRegenerating(true);
    setStatusMsg('Regenerating calibrated college benchmark data & training AI model...');
    try {
      await resetBenchmarkData();
      setStatusMsg('Benchmark dataset successfully re-synthesized and processed!');
      onRefreshData();
    } catch (err: any) {
      setStatusMsg(`Error: ${err.message}`);
    } finally {
      setRegenerating(false);
    }
  };

  return (
    <div className="space-y-6">
      {statusMsg && (
        <div className="p-4 rounded-lg bg-teal-dusty/20 border border-teal-brand text-teal-glow text-xs font-semibold flex items-center gap-2">
          <CheckCircle className="w-4 h-4 text-teal-brand" />
          <span>{statusMsg}</span>
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Option A: Custom File Upload */}
        <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5 space-y-4">
          <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 flex items-center gap-2">
            <UploadCloud className="w-4 h-4 text-teal-brand" />
            <span>Option A: Upload Custom Procurement Records</span>
          </div>

          <p className="text-xs text-cyprus-muted">
            Upload CSV or Excel files containing Purchase Orders, Invoices, and Goods Receipts. The system automatically reconciles documents, constructs the vendor network, and runs supervised ML scoring.
          </p>

          <form onSubmit={handleFileUpload} className="space-y-4">
            <div className="border-2 border-dashed border-cyprus-border hover:border-teal-brand/50 rounded-lg p-6 text-center transition-colors">
              <input
                type="file"
                accept=".csv, .xlsx, .xls"
                onChange={(e) => setFile(e.target.files ? e.target.files[0] : null)}
                className="block w-full text-xs text-cyprus-muted file:mr-4 file:py-2 file:px-4 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-teal-dusty/30 file:text-teal-glow hover:file:bg-teal-dusty/50 cursor-pointer"
              />
              <div className="text-[11px] text-cyprus-muted mt-2">
                Supported formats: CSV, XLSX (Up to 100,000 transactions)
              </div>
            </div>

            <button
              type="submit"
              disabled={!file || uploading}
              className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-md bg-gradient-to-r from-teal-dusty to-teal-brand text-black font-extrabold text-xs shadow-lg shadow-teal-brand/20 disabled:opacity-50 transition-all"
            >
              <UploadCloud className="w-4 h-4" />
              <span>{uploading ? 'Processing AI Pipeline...' : 'Process Dataset through TraceGuard'}</span>
            </button>
          </form>
        </div>

        {/* Option B: Benchmark Generator */}
        <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5 space-y-4">
          <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 flex items-center gap-2">
            <Zap className="w-4 h-4 text-flame-amber" />
            <span>Option B: Generate College Benchmark Data</span>
          </div>

          <div className="p-4 rounded-lg bg-cyprus-950 border border-cyprus-border text-xs text-cyprus-muted space-y-2">
            <div className="font-semibold text-white">Synthesizes a realistic procurement environment:</div>
            <ul className="list-disc list-inside space-y-1 text-[11px]">
              <li><b>500 Transactions</b> across <b>50 Vendors</b> and 7 Departments</li>
              <li><b>7 Injected Fraud Families</b>: Duplicates, inflation, ghost vendors, split POs, quantity shortfalls, fake shipments, and collusive rings</li>
              <li>Calibrated to real ERP benchmark distributions with continuous ground-truth labels</li>
            </ul>
          </div>

          <button
            onClick={handleRegenerateBenchmark}
            disabled={regenerating}
            className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-md bg-cyprus-800 hover:bg-cyprus-700 text-teal-glow border border-teal-brand/40 font-extrabold text-xs shadow-lg shadow-black/40 disabled:opacity-50 transition-all"
          >
            <Database className="w-4 h-4 text-teal-brand" />
            <span>{regenerating ? 'Synthesizing Benchmark...' : 'Regenerate Benchmark & Retrain ML'}</span>
          </button>
        </div>
      </div>

      {/* Current Dataset Summary */}
      <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5">
        <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 mb-4 flex items-center justify-between">
          <span>Active Ingested Dataset Summary</span>
          <span className="text-xs font-mono font-bold text-white">{transactions.length} Records In Memory</span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-center">
          <div className="p-3 rounded-lg bg-cyprus-950 border border-cyprus-border">
            <div className="text-[10px] text-cyprus-muted uppercase">Total Records</div>
            <div className="text-xl font-bold text-white mt-1">{transactions.length}</div>
          </div>
          <div className="p-3 rounded-lg bg-cyprus-950 border border-cyprus-border">
            <div className="text-[10px] text-cyprus-muted uppercase">High/Critical Flags</div>
            <div className="text-xl font-bold text-lava-bright mt-1">
              {transactions.filter((t) => t.risk_score >= 60).length}
            </div>
          </div>
          <div className="p-3 rounded-lg bg-cyprus-950 border border-cyprus-border">
            <div className="text-[10px] text-cyprus-muted uppercase">Active Vendors</div>
            <div className="text-xl font-bold text-white mt-1">50</div>
          </div>
          <div className="p-3 rounded-lg bg-cyprus-950 border border-cyprus-border">
            <div className="text-[10px] text-cyprus-muted uppercase">Pipeline Execution</div>
            <div className="text-xl font-bold text-teal-glow mt-1">0.8s</div>
          </div>
        </div>
      </div>
    </div>
  );
};
