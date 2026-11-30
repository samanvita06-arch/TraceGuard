import React from 'react';
import { Activity, Radio, RefreshCw } from 'lucide-react';

interface HeaderProps {
  title: string;
  subtitle: string;
  streamActive: boolean;
  onToggleStream: () => void;
  onRefreshData: () => void;
  loading: boolean;
}

export const Header: React.FC<HeaderProps> = ({
  title,
  subtitle,
  streamActive,
  onToggleStream,
  onRefreshData,
  loading,
}) => {
  return (
    <header className="flex flex-col md:flex-row md:items-center justify-between pb-5 mb-6 border-b border-cyprus-border gap-4 no-print">
      <div>
        <h1 className="text-xl md:text-2xl font-bold tracking-tight text-white flex items-center gap-2">
          {title}
        </h1>
        <p className="text-xs text-cyprus-muted mt-0.5">{subtitle}</p>
      </div>

      <div className="flex items-center gap-3">
        {/* Live ERP Streaming Toggle */}
        <button
          onClick={onToggleStream}
          className={`flex items-center gap-2 px-3 py-1.5 rounded-md text-xs font-semibold border transition-all duration-200 ${
            streamActive
              ? 'bg-lava-deep/40 text-lava-glow border-lava-bright shadow-lg shadow-lava-bright/10 animate-pulse'
              : 'bg-cyprus-900 text-cyprus-muted border-cyprus-border hover:text-white hover:border-teal-brand/40'
          }`}
          title="Simulate real-time procurement invoices arriving into the fraud pipeline"
        >
          <Radio className={`w-3.5 h-3.5 ${streamActive ? 'text-lava-bright animate-spin' : ''}`} />
          <span>{streamActive ? 'Stop ERP Stream' : '▶ Live ERP Stream Simulator'}</span>
        </button>

        {/* Refresh Pipeline Button */}
        <button
          onClick={onRefreshData}
          disabled={loading}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold bg-cyprus-900 text-teal-glow border border-cyprus-border hover:bg-cyprus-800 hover:border-teal-brand/40 transition-all duration-150"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${loading ? 'animate-spin text-teal-brand' : ''}`} />
          <span>Refresh</span>
        </button>

        {/* Engine Status Badge */}
        <div className="hidden sm:flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold bg-teal-dusty/20 border border-teal-brand/30 text-teal-glow">
          <Activity className="w-3.5 h-3.5 text-teal-brand" />
          <span>AI Fusion: Online</span>
        </div>
      </div>
    </header>
  );
};
