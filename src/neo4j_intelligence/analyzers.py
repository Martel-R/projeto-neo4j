from __future__ import annotations

from collections import defaultdict, deque

from neo4j_intelligence.dataset import build_enterprise_graph, embed_query_text
from neo4j_intelligence.engine import PropertyGraphEngine
from neo4j_intelligence.models import (
    FraudRingFinding,
    GoldenCustomerCluster,
    GraphRAGContextResult,
    GraphRAGHit,
    LgpdGovernanceViolation,
    LineageImpactItem,
    PageRankEntry,
)

SIGNAL_WEIGHTS: dict[str, float] = {
    "BANK_ACCOUNT": 0.96,
    "DEVICE_FP": 0.91,
    "PHONE": 0.86,
}

LINEAGE_REL_TYPES: set[str] = {
    "INGESTED_BY",
    "PRODUCES",
    "TRANSFORMS_INTO",
    "FEEDS_DASHBOARD",
}


class GraphIntelligenceService:
    """Enterprise Graph Analytics: MDM Entity Resolution, Fraud Rings, GDS, Lineage & GraphRAG."""

    def __init__(self, engine: PropertyGraphEngine | None = None) -> None:
        self.engine = engine or build_enterprise_graph()

    # -------------------------------------------------------------------------
    # 1. Master Data Management (MDM) — Weakly Connected Components (WCC)
    # -------------------------------------------------------------------------
    def resolve_mdm_golden_customers(self) -> list[GoldenCustomerCluster]:
        visited: set[str] = set()
        clusters: list[GoldenCustomerCluster] = []
        policyholders = sorted(self.engine.nodes_by_label("Policyholder"), key=lambda n: n.node_id)

        cluster_idx = 1
        for ph in policyholders:
            if ph.node_id in visited:
                continue
            queue: deque[str] = deque([ph.node_id])
            visited.add(ph.node_id)
            member_ids: list[str] = []
            shared_pii_nodes: list[str] = []

            while queue:
                curr = queue.popleft()
                node = self.engine.get_node(curr)
                if not node:
                    continue
                if "Policyholder" in node.labels:
                    member_ids.append(curr)
                    for rel in self.engine.outgoing(curr, {"HAS_IDENTIFIER"}):
                        if rel.end_node_id not in visited:
                            visited.add(rel.end_node_id)
                            queue.append(rel.end_node_id)
                elif "PIIIdentifier" in node.labels:
                    inbound_holders = [
                        r.start_node_id for r in self.engine.incoming(curr, {"HAS_IDENTIFIER"})
                    ]
                    if len(inbound_holders) > 1:
                        shared_pii_nodes.append(curr)
                    for holder_id in inbound_holders:
                        if holder_id not in visited:
                            visited.add(holder_id)
                            queue.append(holder_id)

            if len(member_ids) > 1:
                member_ids.sort()
                member_nodes = [self.engine.get_node(mid) for mid in member_ids]
                canonical = member_nodes[0].properties["full_name"] if member_nodes[0] else member_ids[0]
                signals = sorted(
                    {
                        self.engine.get_node(pid).properties["id_type"]
                        for pid in shared_pii_nodes
                        if self.engine.get_node(pid)
                    }
                )
                sources = sorted(
                    {
                        n.properties["source_system"]
                        for n in member_nodes
                        if n and "source_system" in n.properties
                    }
                )
                conf = max((SIGNAL_WEIGHTS.get(sig, 0.80) for sig in signals), default=0.80)
                if len(signals) >= 2:
                    conf = min(0.99, round(conf + 0.03, 2))
                clusters.append(
                    GoldenCustomerCluster(
                        golden_id=f"GLD-{cluster_idx:04d}",
                        canonical_name=canonical,
                        merged_customer_ids=tuple(member_ids),
                        shared_signals=tuple(signals),
                        source_systems=tuple(sources),
                        confidence_score=conf,
                    )
                )
                cluster_idx += 1

        return clusters

    # -------------------------------------------------------------------------
    # 2. Multi-Hop Fraud Ring & Threshold Structuring ("Smurfing") Detection
    # -------------------------------------------------------------------------
    def detect_fraud_rings(
        self,
        min_sub_threshold_brl: float = 4500.0,
        audit_threshold_brl: float = 5000.0,
    ) -> list[FraudRingFinding]:
        findings: list[FraudRingFinding] = []
        mdm_clusters = self.resolve_mdm_golden_customers()

        # Pattern A: Shared-PII Identity Clusters converging high-value claims on a focal Provider
        ring_seq = 1
        for cluster in mdm_clusters:
            claims_by_provider: dict[str, list[tuple[str, str, float]]] = defaultdict(list)
            for cid in cluster.merged_customer_ids:
                for rel in self.engine.outgoing(cid, {"FILED_CLAIM"}):
                    clm = self.engine.get_node(rel.end_node_id)
                    if not clm:
                        continue
                    for p_rel in self.engine.outgoing(clm.node_id, {"PERFORMED_BY"}):
                        claims_by_provider[p_rel.end_node_id].append(
                            (cid, clm.node_id, float(clm.properties["amount_brl"]))
                        )

            for prv_id, rows in claims_by_provider.items():
                distinct_claimants = sorted({r[0] for r in rows})
                total_brl = round(sum(r[2] for r in rows), 2)
                # Flag only multi-claimant provider concentration above high-exposure threshold
                if len(distinct_claimants) >= 2 and total_brl >= 25000.0:
                    prv = self.engine.get_node(prv_id)
                    prv_name = prv.properties["trade_name"] if prv else prv_id
                    claim_ids = tuple(sorted({r[1] for r in rows}))
                    risk = min(99.5, round(72.0 + len(distinct_claimants) * 6.5 + (total_brl / 15000.0), 1))
                    findings.append(
                        FraudRingFinding(
                            ring_id=f"RING-{ring_seq:03d}",
                            pattern_type="SHARED_PII_PROVIDER_COLLUSION",
                            focal_provider_id=prv_id,
                            focal_provider_name=prv_name,
                            involved_policyholders=tuple(distinct_claimants),
                            shared_pii_types=cluster.shared_signals,
                            claim_ids=claim_ids,
                            total_exposure_brl=total_brl,
                            risk_score=risk,
                            audit_explanation=(
                                f"{len(distinct_claimants)} contas vinculadas por {', '.join(cluster.shared_signals)} "
                                f"concentraram {len(claim_ids)} sinistros (R$ {total_brl:,.2f}) em {prv_name}."
                            ),
                        )
                    )
                    ring_seq += 1

        # Pattern B: Sub-Threshold Structuring ("Smurfing") routed via shared Broker + Provider
        structured_groups: dict[tuple[str, str], list[tuple[str, str, float]]] = defaultdict(list)
        for ph in self.engine.nodes_by_label("Policyholder"):
            brokers = [r.end_node_id for r in self.engine.outgoing(ph.node_id, {"REPRESENTED_BY"})]
            if not brokers:
                continue
            for c_rel in self.engine.outgoing(ph.node_id, {"FILED_CLAIM"}):
                clm = self.engine.get_node(c_rel.end_node_id)
                if not clm:
                    continue
                amt = float(clm.properties["amount_brl"])
                if min_sub_threshold_brl <= amt < audit_threshold_brl:
                    for p_rel in self.engine.outgoing(clm.node_id, {"PERFORMED_BY"}):
                        for brk_id in brokers:
                            structured_groups[(brk_id, p_rel.end_node_id)].append(
                                (ph.node_id, clm.node_id, amt)
                            )

        already_flagged_providers = {f.focal_provider_id for f in findings}
        for (brk_id, prv_id), rows in structured_groups.items():
            if len(rows) >= 3 and prv_id not in already_flagged_providers:
                prv = self.engine.get_node(prv_id)
                prv_name = prv.properties["trade_name"] if prv else prv_id
                holders = tuple(sorted({r[0] for r in rows}))
                c_ids = tuple(sorted({r[1] for r in rows}))
                total_brl = round(sum(r[2] for r in rows), 2)
                findings.append(
                    FraudRingFinding(
                        ring_id=f"RING-{ring_seq:03d}",
                        pattern_type="SUB_THRESHOLD_SMURFING_BROKER_RING",
                        focal_provider_id=prv_id,
                        focal_provider_name=prv_name,
                        involved_policyholders=holders,
                        shared_pii_types=("BROKER_CHANNEL", "PHONE", "DEVICE_FP"),
                        claim_ids=c_ids,
                        total_exposure_brl=total_brl,
                        risk_score=88.4,
                        audit_explanation=(
                            f"Fracionamento de {len(c_ids)} sinistros entre R$ {min_sub_threshold_brl:,.0f} e "
                            f"R$ {audit_threshold_brl:,.0f} via corretora {brk_id} e prestador {prv_name} "
                            f"(total R$ {total_brl:,.2f} aprovado sem alçada manual)."
                        ),
                    )
                )
                ring_seq += 1

        findings.sort(key=lambda f: (-f.total_exposure_brl, f.ring_id))
        return findings

    # -------------------------------------------------------------------------
    # 3. Graph Data Science (GDS) — Iterative PageRank Centrality
    # -------------------------------------------------------------------------
    def compute_risk_pagerank(
        self,
        damping: float = 0.85,
        iterations: int = 30,
        top_n: int = 8,
    ) -> list[PageRankEntry]:
        risk_labels = {"Policyholder", "PIIIdentifier", "InsuranceClaim", "HealthcareProvider", "Broker"}
        nodes = [n for n in self.engine.all_nodes() if risk_labels.intersection(n.labels)]
        node_ids = [n.node_id for n in nodes]
        n_total = len(node_ids)
        if n_total == 0:
            return []

        # Build directed risk-flow projection so shared Providers, Brokers & shared PII
        # accumulate authority from multiple inbound Policyholders/Claims without 1:1 spider traps
        adj: dict[str, list[str]] = defaultdict(list)
        in_degree: dict[str, int] = defaultdict(int)
        valid = set(node_ids)
        for rel in self.engine.all_relationships():
            if rel.start_node_id not in valid or rel.end_node_id not in valid:
                continue
            adj[rel.start_node_id].append(rel.end_node_id)
            in_degree[rel.end_node_id] += 1

        scores = {nid: 1.0 / n_total for nid in node_ids}
        base = (1.0 - damping) / n_total

        for _ in range(iterations):
            dangling_mass = sum(scores[nid] for nid in node_ids if not adj[nid])
            next_scores = {nid: base + damping * (dangling_mass / n_total) for nid in node_ids}
            for nid in node_ids:
                targets = adj[nid]
                if targets:
                    share = damping * (scores[nid] / len(targets))
                    for tgt in targets:
                        next_scores[tgt] += share
            scores = next_scores

        target_hub_labels = {"HealthcareProvider", "Broker", "PIIIdentifier"}
        entries: list[PageRankEntry] = []
        for n in nodes:
            if not target_hub_labels.intersection(n.labels) or in_degree[n.node_id] < 2:
                continue
            disp = (
                n.properties.get("trade_name")
                or n.properties.get("name")
                or f"{n.properties.get('id_type')}:{n.properties.get('id_hash')}"
            )
            entries.append(
                PageRankEntry(
                    node_id=n.node_id,
                    label=n.labels[0],
                    display_name=str(disp),
                    score=round(scores[n.node_id], 5),
                )
            )
        entries.sort(key=lambda e: (-e.score, e.node_id))
        return entries[:top_n]

    # -------------------------------------------------------------------------
    # 4. Enterprise Data Lineage Blast-Radius & LGPD PII Governance
    # -------------------------------------------------------------------------
    def analyze_lineage_impact(self, source_urn: str) -> list[LineageImpactItem]:
        if not self.engine.get_node(source_urn):
            return []
        visited: set[str] = {source_urn}
        queue: deque[tuple[str, tuple[str, ...]]] = deque([(source_urn, (source_urn,))])
        impacted: list[LineageImpactItem] = []

        while queue:
            curr_urn, chain = queue.popleft()
            for rel in self.engine.outgoing(curr_urn, LINEAGE_REL_TYPES):
                nxt = rel.end_node_id
                if nxt in visited:
                    continue
                visited.add(nxt)
                node = self.engine.get_node(nxt)
                if not node:
                    continue
                next_chain = chain + (nxt,)
                asset_cls = node.labels[1] if len(node.labels) > 1 else node.labels[0]
                impacted.append(
                    LineageImpactItem(
                        urn=nxt,
                        asset_class=asset_cls,
                        layer=str(node.properties.get("layer", "UNKNOWN")),
                        owner_squad=str(node.properties.get("owner_squad", "Unassigned")),
                        contains_pii=bool(node.properties.get("contains_pii", False)),
                        pii_masked=bool(node.properties.get("pii_masked", False)),
                        hop_distance=len(next_chain) - 1,
                        lineage_path=next_chain,
                    )
                )
                queue.append((nxt, next_chain))

        impacted.sort(key=lambda item: (item.hop_distance, item.urn))
        return impacted

    def audit_lgpd_unmasked_pii(self) -> list[LgpdGovernanceViolation]:
        violations: list[LgpdGovernanceViolation] = []
        origins = [
            n
            for n in self.engine.nodes_by_label("DataAsset")
            if n.properties.get("layer") == "SOURCE_OLTP" and n.properties.get("contains_pii")
        ]
        for origin in origins:
            pii_cats = tuple(origin.properties.get("pii_categories", ()))
            queue: deque[tuple[str, tuple[str, ...], bool]] = deque(
                [(origin.node_id, (origin.node_id,), bool(origin.properties.get("pii_masked", False)))]
            )
            while queue:
                curr_id, chain, masked_so_far = queue.popleft()
                for rel in self.engine.outgoing(curr_id, LINEAGE_REL_TYPES):
                    nxt_node = self.engine.get_node(rel.end_node_id)
                    if not nxt_node or nxt_node.node_id in chain:
                        continue
                    now_masked = masked_so_far or bool(nxt_node.properties.get("pii_masked", False))
                    next_chain = chain + (nxt_node.node_id,)
                    layer = str(nxt_node.properties.get("layer", ""))
                    if layer in {"GOLD", "BI_SERVING"} and not now_masked:
                        violations.append(
                            LgpdGovernanceViolation(
                                origin_urn=origin.node_id,
                                pii_categories=pii_cats,
                                unmasked_target_urn=nxt_node.node_id,
                                target_layer=layer,
                                accountable_squad=str(nxt_node.properties.get("owner_squad", "")),
                                lineage_chain=next_chain,
                            )
                        )
                    queue.append((nxt_node.node_id, next_chain, now_masked))

        violations.sort(key=lambda v: (v.target_layer, v.unmasked_target_urn))
        return violations

    # -------------------------------------------------------------------------
    # 5. Hybrid GraphRAG (Vector Index ANN + 2-Hop Graph Neighborhood Grounding)
    # -------------------------------------------------------------------------
    def hybrid_graphrag_retrieve(
        self,
        query_text: str,
        top_k: int = 3,
        min_similarity: float = 0.45,
    ) -> GraphRAGContextResult:
        q_vec = embed_query_text(query_text)
        vector_hits = self.engine.vector_query_nodes(
            label="InsuranceClaim",
            embedding_prop="embedding",
            query_vector=q_vec,
            top_k=top_k,
            min_similarity=min_similarity,
        )

        rag_hits: list[GraphRAGHit] = []
        prompt_lines = [
            "### VERIFIED NEO4J GRAPHRAG CONTEXT (VECTOR + 2-HOP TOPOLOGY)",
            f"User Query: {query_text}",
            "",
        ]

        for claim_node, sim in vector_hits:
            claim_id = claim_node.node_id
            claimant_rels = self.engine.incoming(claim_id, {"FILED_CLAIM"})
            provider_rels = self.engine.outgoing(claim_id, {"PERFORMED_BY"})
            claimant_id = claimant_rels[0].start_node_id if claimant_rels else "UNKNOWN"
            provider_id = provider_rels[0].end_node_id if provider_rels else "UNKNOWN"
            prv_node = self.engine.get_node(provider_id)
            prv_name = str(prv_node.properties.get("trade_name", provider_id)) if prv_node else provider_id

            peers: set[str] = set()
            signals: set[str] = set()
            if claimant_id != "UNKNOWN":
                for pii_rel in self.engine.outgoing(claimant_id, {"HAS_IDENTIFIER"}):
                    pii_node = self.engine.get_node(pii_rel.end_node_id)
                    holders = [
                        r.start_node_id
                        for r in self.engine.incoming(pii_rel.end_node_id, {"HAS_IDENTIFIER"})
                        if r.start_node_id != claimant_id
                    ]
                    if holders and pii_node:
                        peers.update(holders)
                        signals.add(str(pii_node.properties.get("id_type")))

            hit = GraphRAGHit(
                claim_id=claim_id,
                vector_similarity=sim,
                amount_brl=float(claim_node.properties["amount_brl"]),
                clinical_summary=str(claim_node.properties["clinical_summary"]),
                claimant_id=claimant_id,
                provider_id=provider_id,
                provider_name=prv_name,
                connected_ring_peers=tuple(sorted(peers)),
                shared_signals=tuple(sorted(signals)),
            )
            rag_hits.append(hit)
            peer_desc = (
                f"peers={list(hit.connected_ring_peers)} via {list(hit.shared_signals)}"
                if hit.connected_ring_peers
                else "no shared-PII peers"
            )
            prompt_lines.append(
                f"- [{hit.claim_id} | cosine={hit.vector_similarity:.4f} | R$ {hit.amount_brl:,.2f}] "
                f"Claimant={hit.claimant_id} -> Provider={hit.provider_name} ({hit.provider_id}) | "
                f"Graph Topology: {peer_desc} | Note: {hit.clinical_summary}"
            )

        return GraphRAGContextResult(
            query_text=query_text,
            hits=tuple(rag_hits),
            grounded_context_prompt="\n".join(prompt_lines),
        )
