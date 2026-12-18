from __future__ import annotations

from neo4j_intelligence.analyzers import GraphIntelligenceService


def test_downstream_lineage_blast_radius_covers_airflow_bigquery_and_superset() -> None:
    svc = GraphIntelligenceService()
    impacted = svc.analyze_lineage_impact("urn:oltp:postgres:claims_core.policyholders")

    assert len(impacted) == 7
    urns = [i.urn for i in impacted]
    assert urns[0] == "urn:airflow:dag:dag_ingest_claims_lakehouse_hourly"
    assert "urn:bigquery:prod:gold_analytics.mart_actuarial_loss_ratio" in urns
    assert "urn:superset:dashboard:exec_sinistralidade_mensal" in urns


def test_lgpd_pii_audit_flags_only_unmasked_gold_and_bi_branches() -> None:
    svc = GraphIntelligenceService()
    violations = svc.audit_lgpd_unmasked_pii()

    flagged_urns = {v.unmasked_target_urn for v in violations}
    assert flagged_urns == {
        "urn:bigquery:prod:gold_operations.adhoc_reimbursement_export",
        "urn:superset:dashboard:painel_auditoria_externa_prestadores",
    }
    # Masked actuarial branch must never be flagged
    assert "urn:bigquery:prod:gold_analytics.mart_actuarial_loss_ratio" not in flagged_urns
    assert "urn:superset:dashboard:exec_sinistralidade_mensal" not in flagged_urns


def test_hybrid_graphrag_combines_vector_similarity_with_2hop_ring_topology() -> None:
    svc = GraphIntelligenceService()
    result = svc.hybrid_graphrag_retrieve(
        "investigar cirurgia ortopédica com prótese importada e reembolso suspeito",
        top_k=3,
    )

    assert len(result.hits) == 3
    top_hit = result.hits[0]
    assert top_hit.provider_id == "PRV-901"
    assert top_hit.vector_similarity > 0.90
    assert len(top_hit.connected_ring_peers) >= 1
    assert "VERIFIED NEO4J GRAPHRAG CONTEXT" in result.grounded_context_prompt
