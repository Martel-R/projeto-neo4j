// ============================================================================
// 03_fraud_rings_and_analytics.cypher
// Multi-Hop Collusion Rings, Neo4j 5 Quantified Path Patterns (QPP),
// Smurfing/Threshold Structuring & Structural Risk Scoring
// ============================================================================

// 1. Neo4j 5 Quantified Path Pattern (QPP):
//    Discover transitive identity clusters (1 to 4 hops of shared PII signals)
//    converging on the same HealthcareProvider with elevated claim volume.
MATCH ((p1:Policyholder)-[:HAS_IDENTIFIER]->(:PIIIdentifier)<-[:HAS_IDENTIFIER]-(p2:Policyholder)){1,3}
WHERE p1.customer_id < p2.customer_id
MATCH (p1)-[:FILED_CLAIM]->(c1:InsuranceClaim)-[:PERFORMED_BY]->(pr:HealthcareProvider)
MATCH (p2)-[:FILED_CLAIM]->(c2:InsuranceClaim)-[:PERFORMED_BY]->(pr)
WITH pr,
     collect(DISTINCT p1.customer_id) + collect(DISTINCT p2.customer_id) AS ring_members,
     count(DISTINCT c1) + count(DISTINCT c2) AS linked_claims,
     round(sum(DISTINCT c1.amount_brl) + sum(DISTINCT c2.amount_brl), 2) AS total_exposure_brl
WHERE size(ring_members) >= 2
RETURN
  pr.provider_id      AS focal_provider_id,
  pr.trade_name       AS focal_provider_name,
  size(ring_members)  AS distinct_members,
  linked_claims       AS suspicious_claim_count,
  total_exposure_brl  AS financial_exposure_brl,
  ring_members        AS involved_policyholders
ORDER BY financial_exposure_brl DESC;

// 2. Threshold Structuring ("Smurfing") Detection:
//    Multiple claims submitted just below the manual audit threshold (R$ 5,000)
//    within a rolling window, routed through a shared Broker & Provider pair.
MATCH (b:Broker)<-[:REPRESENTED_BY]-(p:Policyholder)-[:FILED_CLAIM]->(c:InsuranceClaim)-[:PERFORMED_BY]->(pr:HealthcareProvider)
WHERE c.amount_brl >= $min_sub_threshold_brl
  AND c.amount_brl <  $audit_threshold_brl
WITH b, pr,
     collect(DISTINCT p.customer_id) AS claimants,
     collect(DISTINCT c.claim_id)    AS claims,
     round(sum(c.amount_brl), 2)     AS structured_volume_brl
WHERE size(claims) >= 3
RETURN
  b.broker_id           AS broker_id,
  pr.provider_id        AS provider_id,
  pr.trade_name         AS provider_name,
  size(claimants)       AS unique_claimants,
  size(claims)          AS structured_claims,
  structured_volume_brl AS total_structured_brl
ORDER BY total_structured_brl DESC;

// 3. Shortest Collusion Path Investigation (Audit Explainability for Compliance)
MATCH (p:Policyholder {customer_id: $suspect_customer_id}),
      (pr:HealthcareProvider {provider_id: $target_provider_id})
MATCH path = shortestPath((p)-[*..6]-(pr))
RETURN
  [n IN nodes(path) | labels(n)[0] + ':' + coalesce(n.customer_id, n.provider_id, n.claim_id, n.id_hash)] AS audit_trail_nodes,
  [r IN relationships(path) | type(r)] AS relationship_chain,
  length(path) AS degrees_of_separation;
