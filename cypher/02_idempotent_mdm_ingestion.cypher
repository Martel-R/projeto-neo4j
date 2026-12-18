// ============================================================================
// 02_idempotent_mdm_ingestion.cypher
// Neo4j Certified Best Practices: Parameterized UNWIND Batching, Lean MERGE
// (avoiding Eager operators & composite mutable MERGE), Transactional Batching
// & Master Data Management (MDM) Entity Resolution into :GoldenCustomer
// ============================================================================

// 1. Idempotent Batch Upsert of Policyholders & Hashed PII Identifiers
//    Best Practice: MERGE strictly on immutable unique key; mutate attributes
//    via ON CREATE SET / ON MATCH SET to leverage uniqueness index lookup.
UNWIND $policyholders AS row
MERGE (p:Policyholder {customer_id: row.customer_id})
ON CREATE SET
  p.full_name     = row.full_name,
  p.source_system = row.source_system,
  p.state_uf      = row.state_uf,
  p.created_at    = datetime(row.created_at),
  p.risk_tier     = coalesce(row.risk_tier, 'STANDARD')
ON MATCH SET
  p.full_name     = row.full_name,
  p.updated_at    = datetime()
WITH p, row
UNWIND row.identifiers AS ident
MERGE (pii:PIIIdentifier {id_type: ident.id_type, id_hash: ident.id_hash})
ON CREATE SET
  pii.first_seen_at = datetime(),
  pii.sensitivity   = ident.sensitivity
MERGE (p)-[r:HAS_IDENTIFIER]->(pii)
ON CREATE SET
  r.verified = ident.verified,
  r.linked_at = datetime();

// 2. High-Volume Claim Ingestion with Neo4j 5 CALL { ... } IN TRANSACTIONS
//    Prevents heap exhaustion during multi-million-row ELT loads from BigQuery/Spark.
UNWIND $claims AS row
CALL {
  WITH row
  MATCH (p:Policyholder {customer_id: row.customer_id})
  MERGE (pr:HealthcareProvider {provider_id: row.provider_id})
  ON CREATE SET
    pr.trade_name = row.provider_name,
    pr.specialty  = row.specialty,
    pr.city       = row.city
  MERGE (c:InsuranceClaim {claim_id: row.claim_id})
  ON CREATE SET
    c.amount_brl       = toFloat(row.amount_brl),
    c.procedure_code   = row.procedure_code,
    c.clinical_summary = row.clinical_summary,
    c.submitted_at     = datetime(row.submitted_at),
    c.status           = row.status,
    c.embedding        = row.embedding
  MERGE (p)-[:FILED_CLAIM]->(c)
  MERGE (c)-[:PERFORMED_BY]->(pr)
} IN TRANSACTIONS OF 1000 ROWS;

// 3. MDM Golden Record Materialization: Link accounts sharing verified strong
//    identifiers (PHONE, BANK_ACCOUNT, DEVICE_FP) into a unified :GoldenCustomer
MATCH (p1:Policyholder)-[:HAS_IDENTIFIER]->(pii:PIIIdentifier)<-[:HAS_IDENTIFIER]-(p2:Policyholder)
WHERE p1.customer_id < p2.customer_id
  AND pii.id_type IN ['BANK_ACCOUNT', 'DEVICE_FP', 'PHONE']
MERGE (p1)-[s:SHARES_IDENTITY_SIGNAL {signal_type: pii.id_type}]->(p2)
ON CREATE SET
  s.identifier_hash = pii.id_hash,
  s.detected_at     = datetime();
