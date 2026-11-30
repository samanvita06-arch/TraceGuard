"""
Graph Analytics & Collusive Ring Detection for TraceGuard.
Features:
- Interactive Network Graph Visualizer (Plotly + NetworkX)
- Node sizing by Betweenness Centrality, node coloring by Risk Level
- Edge styling by shared attributes (Shared Bank, Shared Address, Shared Domain)
- Detected Collusive Clusters / Rings Table with member vendor dossiers
- Entity Centrality Rankings (Hub-and-spoke risk analysis)
"""
from __future__ import annotations

import networkx as nx
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

try:
    import data_service
except ImportError:
    from streamlit_app import data_service

PLOTLY_CONFIG = {"displayModeBar": False, "responsive": True}

CHART_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="IBM Plex Sans, sans-serif", color="#8FA8B0", size=12),
    margin=dict(l=10, r=10, t=10, b=10),
)

RISK_NODE_COLORS = {
    "CRITICAL": "#FF3333",
    "HIGH": "#FFB703",
    "MEDIUM": "#00D4C4",
    "LOW": "#007A7A",
}


def show():
    st.markdown("""
    <div style="display:flex; justify-content:space-between; align-items:flex-end; margin-bottom:16px;">
        <div>
            <h1 style="font-size:24px; font-weight:700; margin:0 0 4px 0; color:#F9FAFB;">Vendor Entity Graph & Collusive Rings</h1>
            <p style="font-size:13px; color:#6B7280; margin:0;">Network intelligence identifying hidden corporate cartels, shared bank accounts & synthetic addresses</p>
        </div>
    </div>
    """, unsafe_allow_html=True)

    pm = data_service.get_pipeline()
    graph_data = data_service.get_graph_data()
    G = pm.vendor_graph

    if not G or len(G.nodes) == 0:
        st.warning("No vendor network data initialized. Please generate or upload a dataset.")
        return

    # Network Stats Cards
    n_nodes = len(G.nodes)
    n_edges = len(G.edges)
    clusters = graph_data.get("clusters", [])
    n_clusters = len(clusters)
    high_risk_nodes = sum(1 for _, d in G.nodes(data=True) if d.get("graph_risk_score", 0) > 0.4)

    c1, c2, c3, c4 = st.columns(4)
    with c1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-label">Network Entities (Vendors)</div>
            <div class="metric-value">{n_nodes}</div>
            <div class="metric-sub">Nodes in Graph</div>
        </div>
        """, unsafe_allow_html=True)

    with c2:
        st.markdown(f"""
        <div class="metric-card violet">
            <div class="metric-label">Shared Attribute Links</div>
            <div class="metric-value" style="color:#00D4C4;">{n_edges}</div>
            <div class="metric-sub">Bank / Address / Domain</div>
        </div>
        """, unsafe_allow_html=True)

    with c3:
        st.markdown(f"""
        <div class="metric-card danger">
            <div class="metric-label">Detected Collusive Rings</div>
            <div class="metric-value" style="color:#FF4D4D;">{n_clusters}</div>
            <div class="metric-sub">Multi-Vendor Cartels</div>
        </div>
        """, unsafe_allow_html=True)

    with c4:
        st.markdown(f"""
        <div class="metric-card warning">
            <div class="metric-label">High-Centrality Hubs</div>
            <div class="metric-value" style="color:#FFB703;">{high_risk_nodes}</div>
            <div class="metric-sub">Elevated Graph Risk</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height:12px;'></div>", unsafe_allow_html=True)

    # ── Interactive 2D Network Visualizer ─────────────────────────────────────
    st.markdown("<div class='section-header'>Interactive Entity Network Diagram</div>", unsafe_allow_html=True)

    pos = nx.spring_layout(G, k=0.35, iterations=50, seed=42)

    # Build Edge Traces
    edge_x = []
    edge_y = []
    for u, v in G.edges():
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        edge_x.extend([x0, x1, None])
        edge_y.extend([y0, y1, None])

    edge_trace = go.Scatter(
        x=edge_x,
        y=edge_y,
        line=dict(width=1.5, color="rgba(0, 212, 196, 0.28)"),
        hoverinfo="none",
        mode="lines"
    )

    # Build Node Traces
    node_x = []
    node_y = []
    node_colors = []
    node_sizes = []
    node_texts = []

    for node in G.nodes():
        x, y = pos[node]
        node_x.append(x)
        node_y.append(y)

        attrs = G.nodes[node]
        v_name = attrs.get("vendor_name", node)
        risk = attrs.get("risk_level", "LOW")
        g_score = attrs.get("graph_risk_score", 0.0)
        centrality = attrs.get("centrality", 0.0)
        c_id = attrs.get("cluster_id")
        bank = attrs.get("bank_account", "")

        col = RISK_NODE_COLORS.get(risk, "#007A7A")
        if c_id:
            col = "#D946EF"  # Highlight ring members in violet

        node_colors.append(col)
        node_sizes.append(max(10, min(30, int(12 + centrality * 60))))

        tip = (
            f"<b>{v_name}</b> ({node})<br>"
            f"• Risk Level: {risk}<br>"
            f"• Graph Risk: {round(g_score*100, 1)}%<br>"
            f"• Centrality: {centrality:.4f}<br>"
            f"• Bank Acct: {bank}<br>"
            f"• Ring: {'Cluster #' + str(c_id) if c_id else 'None'}"
        )
        node_texts.append(tip)

    node_trace = go.Scatter(
        x=node_x,
        y=node_y,
        mode="markers+text",
        hoverinfo="text",
        text=[node if G.nodes[node].get("cluster_id") else "" for node in G.nodes()],
        textposition="top center",
        textfont=dict(size=9, color="#7AA2AC"),
        hovertext=node_texts,
        marker=dict(
            color=node_colors,
            size=node_sizes,
            line=dict(width=1.5, color="#0B181D")
        )
    )

    fig_net = go.Figure(data=[edge_trace, node_trace])
    fig_net.update_layout(
        **CHART_LAYOUT,
        height=450,
        showlegend=False,
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
    )
    st.plotly_chart(fig_net, use_container_width=True, config=PLOTLY_CONFIG)

    st.markdown("""
    <div style="display:flex; gap:16px; font-size:11px; color:#7AA2AC; margin-bottom:16px;">
        <span><span style="color:#D946EF; font-size:14px;">●</span> Collusive Ring Member (Cluster)</span>
        <span><span style="color:#FF3333; font-size:14px;">●</span> Critical / Ghost Vendor</span>
        <span><span style="color:#FFB703; font-size:14px;">●</span> High Risk Centrality Hub</span>
        <span><span style="color:#007A7A; font-size:14px;">●</span> Normal Isolated Vendor</span>
    </div>
    """, unsafe_allow_html=True)

    # ── Detected Collusive Rings Table ────────────────────────────────────────
    col_rings, col_hubs = st.columns([1.5, 1.0])

    with col_rings:
        st.markdown("<div class='section-header'>Detected Collusive Vendor Rings (Clusters)</div>", unsafe_allow_html=True)
        if clusters:
            ring_rows = []
            for cl in clusters:
                m_list = cl.get("members", [])
                v_names = [G.nodes[vid].get("vendor_name", vid) for vid in m_list if vid in G.nodes]
                shared_banks = list(set([G.nodes[vid].get("bank_account") for vid in m_list if vid in G.nodes and G.nodes[vid].get("bank_account")]))
                shared_addrs = list(set([G.nodes[vid].get("address") for vid in m_list if vid in G.nodes and G.nodes[vid].get("address")]))

                ring_rows.append({
                    "Ring ID": f"Cluster #{cl.get('cluster_id', 0) + 1}",
                    "Size": f"{len(m_list)} Vendors",
                    "Member Entities": ", ".join(m_list),
                    "Shared Bank Coordinates": ", ".join(shared_banks) if shared_banks else "—",
                    "Shared Physical Address": ", ".join(shared_addrs) if shared_addrs else "—",
                    "Threat Tier": cl.get("risk", "HIGH"),
                })
            st.dataframe(pd.DataFrame(ring_rows), use_container_width=True, hide_index=True)
        else:
            st.info("No collusive multi-vendor clusters detected in the network.")

    with col_hubs:
        st.markdown("<div class='section-header'>Top Network Centrality Hubs</div>", unsafe_allow_html=True)
        hub_list = []
        for node, attrs in G.nodes(data=True):
            if attrs.get("centrality", 0.0) > 0 or attrs.get("graph_risk_score", 0.0) > 0.2:
                hub_list.append({
                    "Vendor ID": node,
                    "Name": attrs.get("vendor_name", node),
                    "Centrality": f"{attrs.get('centrality', 0.0):.4f}",
                    "Graph Risk": f"{round(attrs.get('graph_risk_score', 0.0)*100, 1)}%",
                })
        hub_list.sort(key=lambda x: float(x["Centrality"]), reverse=True)
        if hub_list:
            st.dataframe(pd.DataFrame(hub_list[:8]), use_container_width=True, hide_index=True)
        else:
            st.info("No high-centrality hubs identified.")
