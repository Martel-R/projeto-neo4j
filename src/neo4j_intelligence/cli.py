from __future__ import annotations

import argparse
import sys

from neo4j_intelligence.analyzers import GraphIntelligenceService
from neo4j_intelligence.cypher_loader import audit_cypher_script, load_cypher_scripts
from neo4j_intelligence.engine import Neo4jBoltRepository


def run_demo() -> int:
    svc = GraphIntelligenceService()
    print("=" * 84)
    print(" NEO4J GRAPH INTELLIGENCE PLATFORM — EXECUTIVE & TECHNICAL DEMO")
    print(" Author: Enrique Rodrigues Martel | Neo4j Certified Professional")
    print(" Verification: https://graphacademy.neo4j.com/c/12f017cd-fe07-46b6-a967-66e8eee8a8cf/")
    print("=" * 84)
    print(
        f"[Graph Topology] Nodes: {svc.engine.node_count} | "
        f"Relationships: {svc.engine.relationship_count}"
    )

    scripts = load_cypher_scripts()
    print(f"\n1. CYPHER ENTERPRISE SUITE AUDIT ({len(scripts)} modules)")
    for name, content in scripts.items():
        audit = audit_cypher_script(name, content)
        feats = ", ".join(audit.detected_features)
        print(f"   - {name}: {audit.statement_count} stmts | features=[{feats}]")

    clusters = svc.resolve_mdm_golden_customers()
    print(f"\n2. MASTER DATA MANAGEMENT (MDM) — GOLDEN CUSTOMER CLUSTERS ({len(clusters)} resolved)")
    for c in clusters:
        print(
            f"   - {c.golden_id} ({c.canonical_name}) | accounts={list(c.merged_customer_ids)} | "
            f"signals={list(c.shared_signals)} | confidence={c.confidence_score:.0%}"
        )

    rings = svc.detect_fraud_rings()
    total_exp = sum(r.total_exposure_brl for r in rings)
    print(f"\n3. MULTI-HOP FRAUD RING DETECTION ({len(rings)} rings | Exposure: R$ {total_exp:,.2f})")
    for r in rings:
        print(
            f"   - [{r.ring_id}] {r.pattern_type} @ {r.focal_provider_name} ({r.focal_provider_id})\n"
            f"     Exposure: R$ {r.total_exposure_brl:,.2f} | Risk Score: {r.risk_score}/100 | "
            f"Claims: {list(r.claim_ids)}"
        )

    hubs = svc.compute_risk_pagerank(top_n=5)
    print("\n4. GRAPH DATA SCIENCE (GDS) — TOP RISK HUBS BY PAGERANK")
    for h in hubs:
        print(f"   - [{h.label}] {h.display_name} ({h.node_id}) -> score={h.score:.5f}")

    impact = svc.analyze_lineage_impact("urn:oltp:postgres:claims_core.policyholders")
    violations = svc.audit_lgpd_unmasked_pii()
    print(
        f"\n5. DATA LINEAGE & LGPD GOVERNANCE "
        f"(Downstream Blast Radius: {len(impact)} assets | Unmasked PII Alerts: {len(violations)})"
    )
    for v in violations:
        print(
            f"   - [LGPD ALERT] {v.unmasked_target_urn} (Layer={v.target_layer}, Squad={v.accountable_squad})"
        )

    rag = svc.hybrid_graphrag_retrieve(
        "Investigar reembolso de cirurgia ortopédica com implante de prótese de alto custo"
    )
    print(f"\n6. HYBRID GRAPHRAG RETRIEVAL ({len(rag.hits)} grounded vector + 2-hop hits)")
    print(rag.grounded_context_prompt)
    print("=" * 84)
    return 0


def run_seed(uri: str, user: str, password: str) -> int:
    svc = GraphIntelligenceService()
    with Neo4jBoltRepository(uri=uri, user=user, password=password) as repo:
        repo.verify_connectivity()
        stmts = repo.apply_schema()
        stats = repo.sync_from_engine(svc.engine)
    print(
        f"Seeded Neo4j ({uri}): {stmts} schema statements applied, "
        f"{stats['nodes_synced']} nodes & {stats['relationships_synced']} relationships synced."
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="neo4j-intel")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("demo", help="Run full in-memory Graph Intelligence executive showcase")
    seed_p = sub.add_parser("seed", help="Apply constraints & sync dataset into a running Neo4j 5 instance")
    seed_p.add_argument("--uri", default="bolt://localhost:7687")
    seed_p.add_argument("--user", default="neo4j")
    seed_p.add_argument("--password", required=True)

    args = parser.parse_args(argv)
    if args.command == "demo":
        return run_demo()
    if args.command == "seed":
        return run_seed(args.uri, args.user, args.password)
    return 1


if __name__ == "__main__":
    sys.exit(main())
