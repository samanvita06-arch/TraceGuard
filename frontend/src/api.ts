export interface SummaryData {
  total_transactions: number;
  flagged_transactions: number;
  total_risk_exposure: number;
  fraud_detection_rate: number;
  f1_score: number;
  precision: number;
  recall: number;
  auc_pr?: number;
  auc_roc?: number;
  risk_distribution: {
    LOW: number;
    MEDIUM: number;
    HIGH: number;
    CRITICAL: number;
  };
  fraud_type_distribution: Record<string, number>;
  collusive_clusters: number;
}

export interface TransactionItem {
  transaction_id: string;
  vendor_id: string;
  vendor_name: string;
  department: string;
  category: string;
  amount: number;
  po_amount: number;
  po_number: string;
  gr_amount: number | null;
  gr_number: string | null;
  invoice_amount: number;
  invoice_number: string;
  match_status: 'MATCHED' | 'PARTIAL' | 'UNMATCHED' | 'MISSING_GR';
  discrepancy_amount: number;
  discrepancy_pct: number;
  risk_score: number;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  fraud_flags: string[];
  amount_zscore?: number;
  iqr_flag?: number;
  benford_digit?: number;
  graph_risk_score?: number;
  cluster_id?: number | null;
  vendor_age_days?: number;
  is_new_vendor?: boolean;
  ml_fraud_prob?: number;
  is_fraud?: boolean;
}

export interface SHAPData {
  transaction_id: string;
  predicted_fraud_prob: number;
  top_factors: Array<{
    factor: string;
    label: string;
    impact: number;
  }>;
}

export interface FraudStat {
  fraud_type: string;
  count: number;
  amount_at_risk: number;
  avg_risk_score: number;
}

export interface GraphData {
  nodes: Array<{
    id: string;
    vendor_name: string;
    risk_level: string;
    graph_risk_score: number;
    centrality: number;
    cluster_id: number | null;
    bank_account: string;
    address: string;
  }>;
  edges: Array<{
    source: string;
    target: string;
    type: string;
  }>;
  clusters: Array<{
    cluster_id: number;
    members: string[];
    risk: string;
  }>;
}

export interface ModelMetrics {
  precision: number;
  recall: number;
  f1_score: number;
  accuracy: number;
  roc_auc: number;
  pr_auc: number;
  precision_at_k: Record<string, number>;
}

export interface InvestigationItem {
  id?: number;
  transaction_id: string;
  decision: string;
  auditor: string;
  notes: string;
  timestamp: string;
}

export interface WhatIfRequest {
  amount: number;
  unit_price: number;
  quantity: number;
  category: string;
  department: string;
  vendor_age_days: number;
  po_amount: number;
  gr_amount: number | null;
  is_new_vendor?: boolean;
}

export interface WhatIfResponse {
  risk_score: number;
  risk_level: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL';
  ml_fraud_prob: number;
  match_status: string;
  discrepancy_amount: number;
  discrepancy_pct: number;
  amount_zscore: number;
  detected_flags: string[];
  top_factors: Array<{
    factor: string;
    label: string;
    impact: number;
  }>;
}

const API_BASE = '/api';

export async function fetchSummary(): Promise<SummaryData> {
  const res = await fetch(`${API_BASE}/summary`);
  if (!res.ok) throw new Error('Failed to fetch executive summary');
  return res.json();
}

export async function fetchTransactions(params: {
  search?: string;
  risk_level?: string;
  fraud_type?: string;
  department?: string;
  limit?: number;
}): Promise<{ total: number; items: TransactionItem[] }> {
  const q = new URLSearchParams();
  if (params.search) q.set('search', params.search);
  if (params.risk_level && params.risk_level !== 'ALL') q.set('risk_level', params.risk_level);
  if (params.fraud_type && params.fraud_type !== 'ALL') q.set('fraud_type', params.fraud_type);
  if (params.department && params.department !== 'ALL') q.set('department', params.department);
  if (params.limit) q.set('limit', String(params.limit));

  const res = await fetch(`${API_BASE}/transactions?${q.toString()}`);
  if (!res.ok) throw new Error('Failed to fetch transactions');
  return res.json();
}

export async function fetchTransactionDetail(id: string): Promise<TransactionItem> {
  const res = await fetch(`${API_BASE}/transactions/${encodeURIComponent(id)}`);
  if (!res.ok) throw new Error('Failed to fetch transaction detail');
  return res.json();
}

export async function fetchTransactionSHAP(id: string): Promise<SHAPData> {
  const res = await fetch(`${API_BASE}/transactions/${encodeURIComponent(id)}/shap`);
  if (!res.ok) throw new Error('Failed to fetch SHAP explanation');
  return res.json();
}

export async function fetchFraudStats(): Promise<FraudStat[]> {
  const res = await fetch(`${API_BASE}/fraud-stats`);
  if (!res.ok) throw new Error('Failed to fetch fraud stats');
  return res.json();
}

export async function fetchGraph(): Promise<GraphData> {
  const res = await fetch(`${API_BASE}/graph`);
  if (!res.ok) throw new Error('Failed to fetch network graph');
  return res.json();
}

export async function fetchModelMetrics(): Promise<ModelMetrics> {
  const res = await fetch(`${API_BASE}/model-metrics`);
  if (!res.ok) throw new Error('Failed to fetch model metrics');
  return res.json();
}

export async function fetchInvestigations(): Promise<InvestigationItem[]> {
  const res = await fetch(`${API_BASE}/investigations`);
  if (!res.ok) throw new Error('Failed to fetch investigations');
  return res.json();
}

export async function postInvestigation(decision: {
  transaction_id: string;
  decision: string;
  auditor: string;
  notes: string;
}): Promise<any> {
  const res = await fetch(`${API_BASE}/investigations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(decision),
  });
  if (!res.ok) throw new Error('Failed to record investigation decision');
  return res.json();
}

export async function postWhatIf(req: WhatIfRequest): Promise<WhatIfResponse> {
  const res = await fetch(`${API_BASE}/what-if`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req),
  });
  if (!res.ok) throw new Error('Failed to calculate what-if scenario');
  return res.json();
}

export async function fetchSimulatedStream(): Promise<TransactionItem> {
  const res = await fetch(`${API_BASE}/simulate-stream`);
  if (!res.ok) throw new Error('Failed to stream simulated transaction');
  return res.json();
}

export async function resetBenchmarkData(): Promise<any> {
  const res = await fetch(`${API_BASE}/reset-data`, { method: 'POST' });
  if (!res.ok) throw new Error('Failed to reset benchmark data');
  return res.json();
}
