import React from 'react';
import { 
  LayoutDashboard, 
  ReceiptText, 
  ShieldAlert, 
  Network, 
  FileSearch, 
  Sliders, 
  UploadCloud, 
  Sparkles,
  ShieldCheck
} from 'lucide-react';

export type TabType = 
  | 'dashboard' 
  | 'transactions' 
  | 'fraud_engine' 
  | 'graph' 
  | 'investigation' 
  | 'analytics' 
  | 'what_if' 
  | 'ingestion';

interface SidebarProps {
  currentTab: TabType;
  onSelectTab: (tab: TabType) => void;
  streamActive: boolean;
}

export const Sidebar: React.FC<SidebarProps> = ({ currentTab, onSelectTab, streamActive }) => {
  const navItems: Array<{ id: TabType; label: string; icon: React.ReactNode; badge?: string }> = [
    { id: 'dashboard', label: 'Executive Dashboard', icon: <LayoutDashboard className="w-4 h-4" /> },
    { id: 'transactions', label: 'Transaction Monitor', icon: <ReceiptText className="w-4 h-4" /> },
    { id: 'fraud_engine', label: 'Fraud Detection Engine', icon: <ShieldAlert className="w-4 h-4" /> },
    { id: 'graph', label: 'Graph Analytics', icon: <Network className="w-4 h-4" />, badge: 'Cartels' },
    { id: 'investigation', label: 'Investigation Workspace', icon: <FileSearch className="w-4 h-4" />, badge: 'PDF' },
    { id: 'analytics', label: 'Model Evaluation', icon: <Sliders className="w-4 h-4" /> },
    { id: 'what_if', label: 'What-If Forensic Simulator', icon: <Sparkles className="w-4 h-4" />, badge: 'New' },
    { id: 'ingestion', label: 'Dataset Ingestion', icon: <UploadCloud className="w-4 h-4" /> },
  ];

  return (
    <aside className="w-64 bg-cyprus-950 border-r border-cyprus-border flex flex-col justify-between h-screen sticky top-0 select-none">
      <div>
        {/* Brand Header */}
        <div className="p-5 border-b border-cyprus-border">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-teal-dusty to-cyprus-900 border border-teal-brand/40 flex items-center justify-center shadow-lg shadow-teal-brand/10">
              <span className="text-xl">🛡️</span>
            </div>
            <div>
              <div className="text-lg font-extrabold tracking-tight text-white">
                TraceGuard
              </div>
              <div className="text-[10px] uppercase tracking-wider font-semibold text-teal-brand">
                Supply Chain Security
              </div>
            </div>
          </div>
        </div>

        {/* Navigation Menu */}
        <nav className="p-3 space-y-1">
          {navItems.map((item) => {
            const active = currentTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => onSelectTab(item.id)}
                className={`w-full flex items-center justify-between px-3.5 py-2.5 rounded-md text-xs font-semibold transition-all duration-150 ${
                  active
                    ? 'bg-gradient-to-r from-teal-dusty/40 to-cyprus-600/20 text-teal-glow border-l-2 border-teal-brand shadow-inner shadow-teal-brand/10 font-bold'
                    : 'text-cyprus-muted hover:text-white hover:bg-teal-brand/5'
                }`}
              >
                <div className="flex items-center gap-3">
                  <span className={active ? 'text-teal-brand' : 'text-cyprus-muted'}>
                    {item.icon}
                  </span>
                  <span>{item.label}</span>
                </div>
                {item.badge && (
                  <span className="text-[9px] uppercase font-bold px-1.5 py-0.5 rounded bg-cyprus-900 border border-cyprus-border text-teal-brand">
                    {item.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </div>

      {/* Engine Status & Footer */}
      <div className="p-4 border-t border-cyprus-border bg-obsidian-dark/50">
        <div className="flex items-center justify-between text-xs mb-2">
          <div className="flex items-center gap-2">
            <span className="relative flex h-2 w-2">
              <span className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${streamActive ? 'bg-amber-400' : 'bg-teal-brand'}`}></span>
              <span className={`relative inline-flex rounded-full h-2 w-2 ${streamActive ? 'bg-amber-500' : 'bg-teal-brand'}`}></span>
            </span>
            <span className="font-semibold text-[11px] text-teal-glow">
              {streamActive ? 'ERP Live Streaming...' : 'FastAPI Engine Active'}
            </span>
          </div>
          <ShieldCheck className="w-3.5 h-3.5 text-teal-brand" />
        </div>
        <div className="text-[10px] text-cyprus-muted font-mono flex justify-between">
          <span>Port 8000</span>
          <span>v2.0 (React + XAI)</span>
        </div>
      </div>
    </aside>
  );
};
