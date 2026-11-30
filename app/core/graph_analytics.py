"""Graph analytics: build vendor network, detect collusive rings, compute risk."""
from __future__ import annotations

from collections import defaultdict
from typing import Any, Dict, List

import networkx as nx
import pandas as pd


class GraphAnalyzer:

    def build_vendor_graph(
        self, vendors_df: pd.DataFrame, transactions_df: pd.DataFrame
    ) -> nx.Graph:
        """
        Build an undirected graph where:
        - Nodes = vendors
        - Edges = shared attribute (bank_account, address prefix, email domain)
        """
        G = nx.Graph()

        for _, row in vendors_df.iterrows():
            txn_count = (
                len(transactions_df[transactions_df["vendor_id"] == row["vendor_id"]])
                if not transactions_df.empty
                else 0
            )
            G.add_node(
                row["vendor_id"],
                vendor_name=row.get("vendor_name", ""),
                risk_level=row.get("risk_level", "LOW"),
                is_ghost=bool(row.get("is_ghost", False)),
                cluster_id=int(row["cluster_id"]) if pd.notna(row.get("cluster_id")) else None,
                bank_account=str(row.get("bank_account", "")),
                address=str(row.get("address", "")),
                contact_email=str(row.get("contact_email", "")),
                txn_count=txn_count,
            )

        # Build edge maps
        bank_map: Dict[str, List[str]] = defaultdict(list)
        addr_map: Dict[str, List[str]] = defaultdict(list)
        domain_map: Dict[str, List[str]] = defaultdict(list)

        for _, row in vendors_df.iterrows():
            vid = row["vendor_id"]
            bank = str(row.get("bank_account", ""))
            addr = str(row.get("address", ""))[:10]
            email = str(row.get("contact_email", ""))
            domain = email.split("@")[-1] if "@" in email else ""

            if bank:
                bank_map[bank].append(vid)
            if addr:
                addr_map[addr].append(vid)
            if domain and domain not in {"gmail.com", "yahoo.com", "outlook.com"}:
                domain_map[domain].append(vid)

        def _add_edges(group_map: Dict[str, List[str]], edge_type: str) -> None:
            for _key, vids in group_map.items():
                if len(vids) < 2:
                    continue
                for i in range(len(vids)):
                    for j in range(i + 1, len(vids)):
                        if G.has_edge(vids[i], vids[j]):
                            G[vids[i]][vids[j]]["types"].add(edge_type)
                        else:
                            G.add_edge(vids[i], vids[j], types={edge_type}, weight=1)

        _add_edges(bank_map, "shared_bank")
        _add_edges(addr_map, "shared_address")
        _add_edges(domain_map, "shared_domain")

        return G

    # ------------------------------------------------------------------

    def compute_risk_scores(self, G: nx.Graph) -> Dict[str, float]:
        """
        Betweenness centrality as hub-risk proxy.
        Vendors in components with ≥ 3 members get a +0.3 collusivity bonus.
        Returns vendor_id -> graph_risk_score (0-1).
        """
        if len(G.nodes) == 0:
            return {}

        try:
            centrality = nx.betweenness_centrality(G, normalized=True)
        except Exception:
            centrality = {n: 0.0 for n in G.nodes}

        # Normalise centrality to 0-1
        max_c = max(centrality.values()) if centrality else 1.0
        if max_c == 0:
            max_c = 1.0

        risk_scores: Dict[str, float] = {}
        components = list(nx.connected_components(G))

        node_component: Dict[str, int] = {}
        for comp in components:
            size = len(comp)
            for node in comp:
                node_component[node] = size

        for node in G.nodes:
            base = centrality.get(node, 0.0) / max_c
            comp_size = node_component.get(node, 1)
            collusivity_bonus = 0.3 if comp_size >= 3 else 0.0
            is_ghost = G.nodes[node].get("is_ghost", False)
            ghost_bonus = 0.3 if is_ghost else 0.0
            score = min(1.0, base + collusivity_bonus + ghost_bonus)
            risk_scores[node] = round(score, 4)
            # Store on node
            G.nodes[node]["graph_risk_score"] = score
            G.nodes[node]["centrality"] = round(centrality.get(node, 0.0), 4)

        return risk_scores

    # ------------------------------------------------------------------

    def get_graph_data(self, G: nx.Graph) -> Dict[str, Any]:
        """Return serializable dict suitable for Plotly network visualisation."""
        nodes = []
        for node_id, attrs in G.nodes(data=True):
            nodes.append(
                {
                    "id": node_id,
                    "label": attrs.get("vendor_name", node_id),
                    "risk_level": attrs.get("risk_level", "LOW"),
                    "is_ghost": attrs.get("is_ghost", False),
                    "cluster_id": attrs.get("cluster_id"),
                    "graph_risk_score": attrs.get("graph_risk_score", 0.0),
                    "centrality": attrs.get("centrality", 0.0),
                    "txn_count": attrs.get("txn_count", 0),
                }
            )

        edges = []
        for u, v, attrs in G.edges(data=True):
            edges.append(
                {
                    "source": u,
                    "target": v,
                    "types": list(attrs.get("types", [])),
                    "weight": attrs.get("weight", 1),
                }
            )

        # Clusters: connected components with ≥ 2 nodes
        clusters = []
        for i, comp in enumerate(nx.connected_components(G)):
            if len(comp) >= 2:
                clusters.append(
                    {
                        "cluster_id": i,
                        "members": sorted(comp),
                        "size": len(comp),
                        "risk": "HIGH" if len(comp) >= 3 else "MEDIUM",
                    }
                )

        return {"nodes": nodes, "edges": edges, "clusters": clusters}
