from __future__ import annotations

from neo4j_intelligence.analyzers import GraphIntelligenceService


def test_mdm_entity_resolution_identifies_all_multi_account_clusters() -> None:
    svc = GraphIntelligenceService()
    clusters = svc.resolve_mdm_golden_customers()

    assert len(clusters) == 4
    merged_sets = [set(c.merged_customer_ids) for c in clusters]
    assert {"CUST-1001", "CUST-1002", "CUST-1003"} in merged_sets
    assert {"CUST-2001", "CUST-2002", "CUST-2003"} in merged_sets
    assert {"CUST-3001", "CUST-3002"} in merged_sets
    assert {"CUST-4001", "CUST-4002"} in merged_sets

    for cluster in clusters:
        assert 0.85 <= cluster.confidence_score <= 0.99


def test_fraud_ring_detection_catches_collusion_and_smurfing_without_false_positives() -> None:
    svc = GraphIntelligenceService()
    rings = svc.detect_fraud_rings()

    assert len(rings) == 3
    by_provider = {r.focal_provider_id: r for r in rings}
    assert set(by_provider.keys()) == {"PRV-901", "PRV-902", "PRV-903"}

    # Ring 1: Orthopedic implant collusion across 3 linked accounts
    assert by_provider["PRV-901"].total_exposure_brl == 147600.00
    assert by_provider["PRV-901"].pattern_type == "SHARED_PII_PROVIDER_COLLUSION"

    # Ring 2: Smurfing below R$ 5,000 manual audit threshold
    assert by_provider["PRV-902"].total_exposure_brl == 19630.00
    assert by_provider["PRV-902"].pattern_type == "SUB_THRESHOLD_SMURFING_BROKER_RING"
    assert len(by_provider["PRV-902"].claim_ids) == 4

    # Ring 3: HomeCare equipment shared bank account ring
    assert by_provider["PRV-903"].total_exposure_brl == 60500.00

    # Ensure legitimate MDM customer Ana Beatriz (CUST-4001/4002) is NOT flagged as fraud
    flagged_customers = {cid for r in rings for cid in r.involved_policyholders}
    assert "CUST-4001" not in flagged_customers
    assert "CUST-5001" not in flagged_customers


def test_gds_pagerank_surfaces_high_concentration_hubs() -> None:
    svc = GraphIntelligenceService()
    hubs = svc.compute_risk_pagerank(top_n=6)

    assert len(hubs) == 6
    top_ids = {h.node_id for h in hubs}
    assert "PRV-902" in top_ids or "PRV-901" in top_ids
    assert hubs[0].score >= hubs[-1].score > 0
