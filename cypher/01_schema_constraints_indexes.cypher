// ============================================================================
// 01_schema_constraints_indexes.cypher
// Neo4j 5.x Schema Governance, Uniqueness Constraints & Multi-Modal Indexes
// Author: Enrique Rodrigues Martel — Neo4j Certified Professional
// Verification ID: 12f017cd-fe07-46b6-a967-66e8eee8a8cf
// ============================================================================

// 1. Uniqueness Constraints (automatically back high-selectivity Range Indexes
//    needed for O(1) MERGE lookup and prevention of duplicate entity creation)
CREATE CONSTRAINT golden_entity_id_unique IF NOT EXISTS
FOR (g:GoldenCustomer)
REQUIRE g.golden_id IS UNIQUE;

CREATE CONSTRAINT policyholder_id_unique IF NOT EXISTS
FOR (p:Policyholder)
REQUIRE p.customer_id IS UNIQUE;

CREATE CONSTRAINT provider_id_unique IF NOT EXISTS
FOR (pr:HealthcareProvider)
REQUIRE pr.provider_id IS UNIQUE;

CREATE CONSTRAINT broker_id_unique IF NOT EXISTS
FOR (b:Broker)
REQUIRE b.broker_id IS UNIQUE;

CREATE CONSTRAINT claim_id_unique IF NOT EXISTS
FOR (c:InsuranceClaim)
REQUIRE c.claim_id IS UNIQUE;

CREATE CONSTRAINT identifier_key_unique IF NOT EXISTS
FOR (id:PIIIdentifier)
REQUIRE (id.id_type, id.id_hash) IS UNIQUE;

CREATE CONSTRAINT data_asset_urn_unique IF NOT EXISTS
FOR (a:DataAsset)
REQUIRE a.urn IS UNIQUE;

CREATE CONSTRAINT pipeline_job_id_unique IF NOT EXISTS
FOR (j:PipelineJob)
REQUIRE j.job_id IS UNIQUE;

// 2. Range & Composite Indexes for Selective Filtering & Temporal Windows
CREATE INDEX claim_status_submitted_idx IF NOT EXISTS
FOR (c:InsuranceClaim)
ON (c.status, c.submitted_at);

CREATE INDEX claim_amount_idx IF NOT EXISTS
FOR (c:InsuranceClaim)
ON (c.amount_brl);

CREATE INDEX policyholder_risk_tier_idx IF NOT EXISTS
FOR (p:Policyholder)
ON (p.risk_tier);

CREATE INDEX data_asset_lgpd_idx IF NOT EXISTS
FOR (a:DataAsset)
ON (a.layer, a.contains_pii);

// 3. Full-Text Index for Fuzzy Entity Search & Audit Investigation
CREATE FULLTEXT INDEX claim_medical_notes_ft IF NOT EXISTS
FOR (c:InsuranceClaim)
ON EACH [c.procedure_code, c.clinical_summary];

// 4. Native Neo4j 5 Vector Index for Hybrid GraphRAG Semantic Retrieval
CREATE VECTOR INDEX claim_narrative_embedding_idx IF NOT EXISTS
FOR (c:InsuranceClaim)
ON (c.embedding)
OPTIONS {
  indexConfig: {
    `vector.dimensions`: 8,
    `vector.similarity_function`: 'cosine'
  }
};
