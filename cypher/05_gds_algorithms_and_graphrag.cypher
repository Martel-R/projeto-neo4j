// ============================================================================
// 05_gds_algorithms_and_graphrag.cypher
// Neo4j Graph Data Science (GDS: WCC Entity Resolution + PageRank Risk)
// & Hybrid GraphRAG (Vector Similarity + Deterministic 2-Hop Subgraph Context)
// ============================================================================

// 1. Project In-Memory Graph into GDS Catalog for Sub-Second Graph Algorithms
CALL gds.graph.project(
  'insurance_risk_projection',
  ['Policyholder', 'PIIIdentifier', 'InsuranceClaim', 'HealthcareProvider', 'Broker'],
  {
    HAS_IDENTIFIER:  {orientation: 'UNDIRECTED'},
    FILED_CLAIM:     {orientation: 'NATURAL'},
    PERFORMED_BY:    {orientation: 'NATURAL'},
    REPRESENTED_BY:  {orientation: 'NATURAL'}
  }
)
YIELD graphName, nodeCount, relationshipCount;

// 2. Weakly Connected Components (WCC) for Scalable MDM Entity Resolution
CALL gds.wcc.stream('insurance_risk_projection')
YIELD nodeId, componentId
WITH gds.util.asNode(nodeId) AS node, componentId
WHERE 'Policyholder' IN labels(node)
WITH componentId, collect(node.customer_id) AS resolved_accounts
WHERE size(resolved_accounts) > 1
RETURN
  componentId             AS mdm_golden_cluster_id,
  size(resolved_accounts) AS linked_account_count,
  resolved_accounts       AS merged_customer_ids
ORDER BY linked_account_count DESC;

// 3. PageRank Centrality to Identify High-Influence Collusion Hubs
CALL gds.pageRank.stream('insurance_risk_projection', {
  maxIterations: 25,
  dampingFactor: 0.85
})
YIELD nodeId, score
WITH gds.util.asNode(nodeId) AS entity, round(score, 5) AS pagerank_score
WHERE any(lbl IN labels(entity) WHERE lbl IN ['HealthcareProvider', 'PIIIdentifier', 'Broker'])
RETURN
  labels(entity)[0] AS entity_type,
  coalesce(entity.provider_id, entity.broker_id, entity.id_hash) AS entity_key,
  pagerank_score
ORDER BY pagerank_score DESC
LIMIT 15;

// 4. Hybrid GraphRAG Retrieval:
//    Step A: Semantic ANN lookup via Neo4j 5 Vector Index on claim embeddings
//    Step B: Deterministic 2-hop graph expansion returning verifiable PII sharing,
//            provider concentration and co-claimant topology for LLM grounding.
CALL db.index.vector.queryNodes('claim_narrative_embedding_idx', $top_k, $query_embedding)
YIELD node AS claim, score AS semantic_similarity
WHERE semantic_similarity >= $min_similarity
MATCH (claimant:Policyholder)-[:FILED_CLAIM]->(claim)-[:PERFORMED_BY]->(provider:HealthcareProvider)
OPTIONAL MATCH (claimant)-[:HAS_IDENTIFIER]->(pii:PIIIdentifier)<-[:HAS_IDENTIFIER]-(peer:Policyholder)
WHERE claimant <> peer
RETURN
  claim.claim_id                  AS claim_id,
  round(semantic_similarity, 4)   AS vector_score,
  claim.amount_brl                AS amount_brl,
  claim.clinical_summary          AS clinical_summary,
  claimant.customer_id            AS claimant_id,
  provider.provider_id            AS provider_id,
  provider.trade_name             AS provider_name,
  collect(DISTINCT {
    peer_customer_id: peer.customer_id,
    shared_signal: pii.id_type
  })                              AS connected_ring_evidence
ORDER BY vector_score DESC;
