from __future__ import annotations

from neo4j_intelligence.cypher_loader import audit_cypher_script, load_cypher_scripts


def test_all_five_enterprise_cypher_modules_present() -> None:
    scripts = load_cypher_scripts()
    assert list(scripts.keys()) == [
        "01_schema_constraints_indexes.cypher",
        "02_idempotent_mdm_ingestion.cypher",
        "03_fraud_rings_and_analytics.cypher",
        "04_data_lineage_lgpd_governance.cypher",
        "05_gds_algorithms_and_graphrag.cypher",
    ]


def test_cypher_scripts_follow_neo4j_certified_best_practices() -> None:
    scripts = load_cypher_scripts()
    all_features: set[str] = set()

    for filename, text in scripts.items():
        audit = audit_cypher_script(filename, text)
        assert audit.statement_count >= 2, f"{filename} should define multiple statements"
        assert audit.has_Balanced_delimiters, f"Unbalanced Cypher delimiters in {filename}"
        assert not audit.has_unbounded_variable_path, (
            f"Unbounded [*] variable-length path anti-pattern detected in {filename}"
        )
        all_features.update(audit.detected_features)

    for operational_file in (
        "02_idempotent_mdm_ingestion.cypher",
        "03_fraud_rings_and_analytics.cypher",
        "04_data_lineage_lgpd_governance.cypher",
        "05_gds_algorithms_and_graphrag.cypher",
    ):
        audit = audit_cypher_script(operational_file, scripts[operational_file])
        assert audit.uses_parameters, f"{operational_file} must use $parameters for query plan caching"

    expected_certified_features = {
        "UNIQUENESS_CONSTRAINT",
        "COMPOSITE_OR_RANGE_INDEX",
        "FULLTEXT_INDEX",
        "VECTOR_INDEX_NEO4J5",
        "UNWIND_BATCHING",
        "IN_TRANSACTIONS_BATCH",
        "QUANTIFIED_PATH_PATTERNS",
        "SHORTEST_PATH",
        "GDS_ALGORITHMS",
        "HYBRID_GRAPHRAG_VECTOR",
    }
    assert expected_certified_features.issubset(all_features)
