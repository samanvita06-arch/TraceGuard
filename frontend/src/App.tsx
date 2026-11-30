import { useState, useEffect, useRef } from 'react';
import { 
  fetchSummary, 
  fetchTransactions, 
  fetchGraph, 
  fetchModelMetrics, 
  fetchInvestigations, 
  fetchSimulatedStream,
  SummaryData, 
  TransactionItem, 
  GraphData, 
  ModelMetrics, 
  InvestigationItem 
} from './api';
import { Sidebar, TabType } from './components/Sidebar';
import { Header } from './components/Header';
import { DashboardView } from './components/DashboardView';
import { TransactionsView } from './components/TransactionsView';
import { FraudEngineView } from './components/FraudEngineView';
import { GraphAnalyticsView } from './components/GraphAnalyticsView';
import { InvestigationView } from './components/InvestigationView';
import { AnalyticsView } from './components/AnalyticsView';
import { WhatIfSimulatorView } from './components/WhatIfSimulatorView';
import { DatasetIngestionView } from './components/DatasetIngestionView';
import { AlertCircle } from 'lucide-react';

export function App() {
  const [currentTab, setCurrentTab] = useState<TabType>('dashboard');
  const [summary, setSummary] = useState<SummaryData | null>(null);
  const [transactions, setTransactions] = useState<TransactionItem[]>([]);
  const [graphData, setGraphData] = useState<GraphData | null>(null);
  const [metrics, setMetrics] = useState<ModelMetrics | null>(null);
  const [investigations, setInvestigations] = useState<InvestigationItem[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [preselectedId, setPreselectedId] = useState<string>('');

  // Live ERP Streaming State
  const [streamActive, setStreamActive] = useState<boolean>(false);
  const [streamToast, setStreamToast] = useState<{ id: string; risk: number; vendor: string } | null>(null);
  const streamIntervalRef = useRef<any>(null);

  const loadAllData = async () => {
    setLoading(true);
    try {
      const [sumRes, txRes, gRes, mRes, invRes] = await Promise.all([
        fetchSummary(),
        fetchTransactions({ limit: 500 }),
        fetchGraph(),
        fetchModelMetrics(),
        fetchInvestigations(),
      ]);
      setSummary(sumRes);
      setTransactions(txRes.items || []);
      setGraphData(gRes);
      setMetrics(mRes);
      setInvestigations(invRes || []);
    } catch (err) {
      console.error('Error loading data:', err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAllData();
  }, []);

  // Handle Live ERP Stream Simulator
  useEffect(() => {
    if (streamActive) {
      streamIntervalRef.current = setInterval(async () => {
        try {
          const newTx = await fetchSimulatedStream();
          setTransactions((prev) => [newTx, ...prev.slice(0, 499)]);
          if (newTx.risk_score >= 60) {
            setStreamToast({
              id: newTx.transaction_id,
              risk: newTx.risk_score,
              vendor: newTx.vendor_name,
            });
            setTimeout(() => setStreamToast(null), 3500);
          }
        } catch {
          // stream error
        }
      }, 2500);
    } else {
      if (streamIntervalRef.current) clearInterval(streamIntervalRef.current);
    }

    return () => {
      if (streamIntervalRef.current) clearInterval(streamIntervalRef.current);
    };
  }, [streamActive]);

  const handleNavigateToInvestigation = (id: string) => {
    setPreselectedId(id);
    setCurrentTab('investigation');
  };

  const getPageMeta = () => {
    switch (currentTab) {
      case 'dashboard':
        return {
          title: 'Executive Fraud Intelligence',
          subtitle: 'Real-time continuous audit across Purchase Orders, Invoices, Goods Receipts & Entity Networks',
        };
      case 'transactions':
        return {
          title: 'Transaction Monitor & Forensic Search',
          subtitle: 'Multi-criteria search, three-way match reconciliation audit, and local SHAP feature attribution',
        };
      case 'fraud_engine':
        return {
          title: 'Algorithmic Fraud Detection Engines',
          subtitle: 'Deep dives into the 7 procurement fraud families, Benford’s Law Chi-Square distribution & MAD Robust Z-scores',
        };
      case 'graph':
        return {
          title: 'Vendor Entity Graph & Collusive Rings',
          subtitle: 'Network intelligence detecting bid-rigging cartels, shared bank accounts, and synthetic addresses',
        };
      case 'investigation':
        return {
          title: 'Auditor Investigation Workspace & Case Docket',
          subtitle: 'Review forensic evidence, examine document discrepancies, and generate formal legal audit PDF reports',
        };
      case 'analytics':
        return {
          title: 'Quantitative Model Evaluation & Sensitivity',
          subtitle: 'Precision, recall, PR-AUC, confusion matrix, and dynamic classification decision threshold tuning',
        };
      case 'what_if':
        return {
          title: 'Counterfactual "What-If" Forensic Simulator',
          subtitle: 'Dynamically manipulate transaction variables and observe instant risk recalibration and SHAP attribution',
        };
      case 'ingestion':
        return {
          title: 'Dataset Ingestion & Pipeline Runner',
          subtitle: 'Upload custom enterprise procurement spreadsheets or regenerate calibrated college benchmark test data',
        };
    }
  };

  const pageMeta = getPageMeta();

  return (
    <div className="flex min-h-screen bg-obsidian text-[#E2ECEF]">
      {/* Sidebar Navigation */}
      <Sidebar
        currentTab={currentTab}
        onSelectTab={setCurrentTab}
        streamActive={streamActive}
      />

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col p-6 lg:p-8 max-w-[1600px] mx-auto w-full">
        <Header
          title={pageMeta.title}
          subtitle={pageMeta.subtitle}
          streamActive={streamActive}
          onToggleStream={() => setStreamActive((prev) => !prev)}
          onRefreshData={loadAllData}
          loading={loading}
        />

        {/* Live Stream Alert Toast */}
        {streamToast && (
          <div className="fixed bottom-6 right-6 z-50 bg-lava-deep/90 border border-lava-bright text-white p-4 rounded-lg shadow-2xl shadow-lava-bright/30 flex items-center gap-3 animate-in slide-in-from-bottom-5 duration-300 no-print">
            <AlertCircle className="w-6 h-6 text-lava-bright shrink-0 animate-bounce" />
            <div>
              <div className="text-xs font-extrabold uppercase tracking-wide text-lava-glow">
                Live ERP Stream Flag: High Risk Detected!
              </div>
              <div className="text-xs text-white/90 mt-0.5">
                <b className="font-mono">{streamToast.id}</b> ({streamToast.vendor}) scored{' '}
                <b className="text-lava-bright font-mono">{streamToast.risk.toFixed(1)}/100</b>
              </div>
            </div>
            <button
              onClick={() => handleNavigateToInvestigation(streamToast.id)}
              className="ml-3 px-2.5 py-1 rounded bg-lava-bright text-black font-extrabold text-xs hover:brightness-110 whitespace-nowrap"
            >
              Examine
            </button>
          </div>
        )}

        {/* Dynamic Page Views */}
        <div className="flex-1">
          {currentTab === 'dashboard' && (
            <DashboardView
              summary={summary}
              recentAlerts={transactions.filter((t) => t.risk_level === 'CRITICAL' || t.risk_score >= 60)}
              onNavigateToInvestigation={handleNavigateToInvestigation}
            />
          )}

          {currentTab === 'transactions' && (
            <TransactionsView
              transactions={transactions}
              onSelectForInvestigation={handleNavigateToInvestigation}
            />
          )}

          {currentTab === 'fraud_engine' && (
            <FraudEngineView transactions={transactions} />
          )}

          {currentTab === 'graph' && (
            <GraphAnalyticsView graphData={graphData} />
          )}

          {currentTab === 'investigation' && (
            <InvestigationView
              transactions={transactions}
              investigations={investigations}
              preselectedId={preselectedId}
              onRefreshInvestigations={async () => {
                const inv = await fetchInvestigations();
                setInvestigations(inv || []);
              }}
            />
          )}

          {currentTab === 'analytics' && (
            <AnalyticsView metrics={metrics} transactions={transactions} />
          )}

          {currentTab === 'what_if' && <WhatIfSimulatorView />}

          {currentTab === 'ingestion' && (
            <DatasetIngestionView
              transactions={transactions}
              onRefreshData={loadAllData}
            />
          )}
        </div>
      </main>
    </div>
  );
}

export default App;
