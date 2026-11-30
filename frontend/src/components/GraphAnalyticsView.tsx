import React, { useState } from 'react';
import { GraphData } from '../api';
import { Network, ShieldAlert, KeyRound, Building2 } from 'lucide-react';

interface GraphAnalyticsViewProps {
  graphData: GraphData | null;
}

export const GraphAnalyticsView: React.FC<GraphAnalyticsViewProps> = ({ graphData }) => {
  const [selectedClusterId, setSelectedClusterId] = useState<number | null>(null);

  if (!graphData || !graphData.nodes.length) {
    return (
      <div className="flex items-center justify-center py-24 text-cyprus-muted text-sm">
        Loading vendor entity network & collusive rings...
      </div>
    );
  }

  const nodes = graphData.nodes;
  const edges = graphData.edges;
  const clusters = graphData.clusters || [];

  const highRiskNodes = nodes.filter((n) => n.graph_risk_score > 0.4);

  return (
    <div className="space-y-6">
      {/* ── Top Metric Cards ────────────────────────────────────────── */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3.5">
        <div className="bg-cyprus-900 border border-cyprus-border border-l-4 border-l-teal-brand rounded-lg p-4 shadow-lg shadow-black/20">
          <div className="flex items-center justify-between text-xs font-bold text-cyprus-muted uppercase tracking-wider mb-1">
            <span>Network Entities</span>
            <Network className="w-3.5 h-3.5 text-teal-brand" />
          </div>
          <div className="text-2xl font-extrabold text-white tracking-tight">{nodes.length}</div>
          <div className="text-[11px] text-cyprus-muted mt-1">Vendor Master Records</div>
        </div>

        <div className="bg-cyprus-900 border border-cyprus-border border-l-4 border-l-teal-dusty rounded-lg p-4 shadow-lg shadow-black/20">
          <div className="flex items-center justify-between text-xs font-bold text-cyprus-muted uppercase tracking-wider mb-1">
            <span>Shared Attribute Edges</span>
            <KeyRound className="w-3.5 h-3.5 text-teal-dusty" />
          </div>
          <div className="text-2xl font-extrabold text-teal-glow tracking-tight">{edges.length}</div>
          <div className="text-[11px] text-cyprus-muted mt-1">Bank, Address & Tax Links</div>
        </div>

        <div className="bg-gradient-to-br from-mahogany/70 to-cyprus-900 border border-lava-deep border-l-4 border-l-lava-bright rounded-lg p-4 shadow-lg shadow-black/20">
          <div className="flex items-center justify-between text-xs font-bold text-lava-glow uppercase tracking-wider mb-1">
            <span>Collusive Rings</span>
            <ShieldAlert className="w-3.5 h-3.5 text-lava-bright" />
          </div>
          <div className="text-2xl font-extrabold text-lava-glow tracking-tight">{clusters.length}</div>
          <div className="text-[11px] text-cyprus-muted mt-1">Coordinated Bid-Rigging Cartels</div>
        </div>

        <div className="bg-gradient-to-br from-[#1c1202] to-cyprus-900 border border-amber-900/40 border-l-4 border-l-flame-amber rounded-lg p-4 shadow-lg shadow-black/20">
          <div className="flex items-center justify-between text-xs font-bold text-flame-amber uppercase tracking-wider mb-1">
            <span>Centrality Hubs</span>
            <Building2 className="w-3.5 h-3.5 text-flame-amber" />
          </div>
          <div className="text-2xl font-extrabold text-flame-amber tracking-tight">{highRiskNodes.length}</div>
          <div className="text-[11px] text-cyprus-muted mt-1">Betweenness Centrality &gt; 0.05</div>
        </div>
      </div>

      {/* ── 2D Graph Visualizer (Interactive SVG Node-Link Canvas) ─────── */}
      <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5 shadow-lg shadow-black/20">
        <div className="flex items-center justify-between border-b border-cyprus-border pb-3 mb-4">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-teal-glow">
              Interactive Entity Network Graph Diagram
            </h3>
            <p className="text-[11px] text-cyprus-muted mt-0.5">
              Purple clusters highlight collusive rings sharing bank accounts or physical street addresses
            </p>
          </div>
          <div className="flex items-center gap-4 text-xs">
            <span className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-[#D946EF] inline-block" /> Ring Member
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-lava-bright inline-block" /> Critical / Ghost Vendor
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-flame-amber inline-block" /> High Centrality Hub
            </span>
            <span className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full bg-teal-dusty inline-block" /> Normal Vendor
            </span>
          </div>
        </div>

        {/* 2D SVG Network Representation */}
        <div className="relative bg-obsidian-dark border border-cyprus-border/60 rounded-lg p-4 h-[380px] overflow-hidden flex items-center justify-center">
          <svg className="w-full h-full" viewBox="0 0 800 400">
            {/* Render Links */}
            <g stroke="rgba(0, 212, 196, 0.25)" strokeWidth="1.5">
              {edges.slice(0, 40).map((edge, idx) => {
                const sIdx = nodes.findIndex((n) => n.id === edge.source);
                const tIdx = nodes.findIndex((n) => n.id === edge.target);
                if (sIdx === -1 || tIdx === -1) return null;

                // Deterministic circular layout coordinates for display
                const sAngle = (sIdx / nodes.length) * 2 * Math.PI;
                const tAngle = (tIdx / nodes.length) * 2 * Math.PI;
                const sx = 400 + 300 * Math.cos(sAngle);
                const sy = 200 + 150 * Math.sin(sAngle);
                const tx = 400 + 300 * Math.cos(tAngle);
                const ty = 200 + 150 * Math.sin(tAngle);

                return <line key={idx} x1={sx} y1={sy} x2={tx} y2={ty} />;
              })}
            </g>

            {/* Render Nodes */}
            {nodes.slice(0, 36).map((node, idx) => {
              const angle = (idx / Math.min(36, nodes.length)) * 2 * Math.PI;
              const radiusX = node.cluster_id !== null ? 180 : 310;
              const radiusY = node.cluster_id !== null ? 100 : 160;
              const cx = 400 + radiusX * Math.cos(angle);
              const cy = 200 + radiusY * Math.sin(angle);

              const isRing = node.cluster_id !== null;
              const isCrit = node.risk_level === 'CRITICAL';
              const isHigh = node.risk_level === 'HIGH';
              const color = isRing ? '#D946EF' : isCrit ? '#FF3333' : isHigh ? '#FFB703' : '#007A7A';

              return (
                <g key={node.id} className="cursor-pointer group">
                  <circle
                    cx={cx}
                    cy={cy}
                    r={isRing ? 10 : 7}
                    fill={color}
                    stroke="#0B181D"
                    strokeWidth="2"
                    className="transition-transform group-hover:scale-125"
                  />
                  <text
                    x={cx}
                    y={cy - 12}
                    textAnchor="middle"
                    fill="#7AA2AC"
                    fontSize="9"
                    fontFamily="Fira Code"
                    className="pointer-events-none select-none opacity-80 group-hover:opacity-100 group-hover:fill-white"
                  >
                    {node.id}
                  </text>
                  <title>{`${node.vendor_name} (${node.id})\nRisk: ${node.risk_level}\nBank: ${node.bank_account || 'N/A'}\nRing: ${node.cluster_id ? 'Cluster #' + node.cluster_id : 'None'}`}</title>
                </g>
              );
            })}
          </svg>
        </div>
      </div>

      {/* ── Detected Collusive Rings Table ───────────────────────────── */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5">
          <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 mb-4 flex items-center justify-between">
            <span>Detected Multi-Vendor Collusive Cartels</span>
            <span className="text-[10px] text-lava-bright font-mono font-bold">
              {clusters.length} Rings Flagged
            </span>
          </div>

          <div className="space-y-3">
            {clusters.map((cl, i) => (
              <div
                key={i}
                onClick={() => setSelectedClusterId(cl.cluster_id)}
                className={`p-3.5 rounded-lg border cursor-pointer transition-all ${
                  selectedClusterId === cl.cluster_id
                    ? 'bg-mahogany/40 border-lava-bright text-white'
                    : 'bg-cyprus-950 border-cyprus-border text-cyprus-muted hover:border-cyprus-muted'
                }`}
              >
                <div className="flex justify-between items-center mb-1.5">
                  <span className="text-xs font-bold text-white flex items-center gap-2">
                    <span className="w-2.5 h-2.5 rounded-full bg-[#D946EF]" />
                    Collusive Ring #{cl.cluster_id + 1}
                  </span>
                  <span className="bg-lava-deep/40 text-lava-bright border border-lava-bright/30 text-[10px] font-bold px-2 py-0.5 rounded">
                    {cl.risk} THREAT
                  </span>
                </div>
                <div className="text-xs text-cyprus-muted">
                  Member Entities ({cl.members.length}):{' '}
                  <span className="text-white font-mono">{cl.members.join(', ')}</span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Centrality Rankings */}
        <div className="bg-cyprus-900 border border-cyprus-border rounded-lg p-5">
          <div className="text-xs font-bold uppercase tracking-wider text-teal-glow border-b border-cyprus-border pb-2.5 mb-4">
            Network Centrality Hubs (Betweenness Score)
          </div>

          <div className="overflow-x-auto max-h-[300px] overflow-y-auto">
            <table className="w-full text-left text-xs border-collapse">
              <thead className="sticky top-0 bg-cyprus-950/95 border-b border-cyprus-border text-[11px] font-bold text-cyprus-muted uppercase">
                <tr>
                  <th className="py-2 px-3">Vendor</th>
                  <th className="py-2 px-3">Betweenness</th>
                  <th className="py-2 px-3">Risk Level</th>
                  <th className="py-2 px-3 text-right">Graph Risk</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-cyprus-border/60">
                {nodes
                  .filter((n) => n.centrality > 0 || n.graph_risk_score > 0.15)
                  .sort((a, b) => b.centrality - a.centrality)
                  .slice(0, 6)
                  .map((n) => (
                    <tr key={n.id} className="hover:bg-cyprus-800/40">
                      <td className="py-2.5 px-3">
                        <span className="font-semibold text-white">{n.vendor_name}</span>
                        <div className="text-[10px] text-cyprus-muted font-mono">{n.id}</div>
                      </td>
                      <td className="py-2.5 px-3 font-mono text-teal-glow">{n.centrality.toFixed(4)}</td>
                      <td className="py-2.5 px-3">
                        <span
                          className={`px-1.5 py-0.5 rounded text-[10px] font-bold border ${
                            n.risk_level === 'CRITICAL'
                              ? 'bg-lava-deep/40 text-lava-bright border-lava-bright/30'
                              : 'bg-amber-950/40 text-flame-amber border-flame-amber/30'
                          }`}
                        >
                          {n.risk_level}
                        </span>
                      </td>
                      <td className="py-2.5 px-3 text-right font-mono text-white">
                        {(n.graph_risk_score * 100).toFixed(1)}%
                      </td>
                    </tr>
                  ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
};
