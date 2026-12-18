// ============================================================================
// 04_data_lineage_lgpd_governance.cypher
// End-to-End Enterprise Data Lineage (OLTP -> Airflow -> BigQuery -> BI)
// Schema Change Blast-Radius Analysis & LGPD / DPO Sensitive PII Propagation
// ============================================================================

// 1. Downstream Blast-Radius Analysis:
//    Given an upstream table/topic schema change ($source_urn), compute every
//    impacted Airflow DAG, BigQuery Bronze/Silver/Gold table and BI Dashboard.
MATCH path = (src:DataAsset {urn: $source_urn})-[:INGESTED_BY|PRODUCES|TRANSFORMS_INTO|FEEDS_DASHBOARD*1..8]->(downstream)
WITH downstream, min(length(path)) AS hop_distance, collect(path)[0] AS sample_path
RETURN
  downstream.urn          AS impacted_urn,
  labels(downstream)[0]   AS asset_class,
  downstream.layer        AS lakehouse_layer,
  downstream.owner_squad  AS owner_squad,
  downstream.contains_pii AS carries_lgpd_pii,
  hop_distance            AS dependency_depth
ORDER BY dependency_depth ASC, impacted_urn ASC;

// 2. LGPD Art. 18 / DPO Governance Audit:
//    Detect Gold-layer or External BI assets consuming PII upstream without
//    an active masking/anonymization policy along the lineage path.
MATCH path = (origin:DataAsset {contains_pii: true})-[:INGESTED_BY|PRODUCES|TRANSFORMS_INTO|FEEDS_DASHBOARD*1..8]->(target:DataAsset)
WHERE target.layer IN ['GOLD', 'BI_SERVING']
  AND NONE(n IN nodes(path) WHERE coalesce(n.pii_masked, false) = true)
RETURN
  origin.urn           AS pii_origin_urn,
  origin.pii_categories AS pii_categories,
  target.urn           AS unmasked_consumer_urn,
  target.layer         AS target_layer,
  target.owner_squad   AS accountable_squad,
  [n IN nodes(path) | coalesce(n.urn, n.job_id)] AS lineage_chain
ORDER BY target.layer, target.urn;
