<div align="center">

<a href="https://graphacademy.neo4j.com/c/12f017cd-fe07-46b6-a967-66e8eee8a8cf/">
  <img src="./assets/neo4j-certified-banner.svg?v=2" alt="Neo4j Graph Intelligence Platform — Enrique Rodrigues Martel (Neo4j Certified Professional)" width="100%" />
</a>

<br />

[![Neo4j Certified Professional](https://img.shields.io/badge/Neo4j_Certified_Professional-Verified_12f017cd-018BFF?style=for-the-badge&logo=neo4j&logoColor=white)](https://graphacademy.neo4j.com/c/12f017cd-fe07-46b6-a967-66e8eee8a8cf/)
[![Neo4j 5.26](https://img.shields.io/badge/Neo4j-5.26_LTS_%2B_GDS_%2B_APOC-0A6ED1?style=for-the-badge&logo=neo4j&logoColor=white)](./docker-compose.yml)
[![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B_%7C_FastAPI-3776AB?style=for-the-badge&logo=python&logoColor=white)](./pyproject.toml)
[![Tests Passing](https://img.shields.io/badge/Pytest_Suite-10%2F10_Passing-10B981?style=for-the-badge&logo=pytest&logoColor=white)](./tests/)

</div>

---

## Visão Executiva & Propósito Arquitetural

Este repositório apresenta uma **Plataforma Corporativa de Inteligência em Grafos (Neo4j 5 + Python + FastAPI)** projetada e mantida por **Enrique Rodrigues Martel** — **Senior Data Engineer** & **[Neo4j Certified Professional](https://graphacademy.neo4j.com/c/12f017cd-fe07-46b6-a967-66e8eee8a8cf/)** (`Verification ID: 12f017cd-fe07-46b6-a967-66e8eee8a8cf`).

Em operações críticas de **Saúde Suplementar, Seguros, Serviços Financeiros e Governança de Data Lakehouse**, consultas relacionais tradicionais sofrem degradação exponencial quando precisam cruzar **3 a 8 graus de separação** (contas duplicadas entre ERPs legados e canais digitais, anéis de colusão compartilhando dados bancários/dispositivos e linhagem fim-a-fim de dados sensíveis sob a **LGPD**).

Esta plataforma resolve quatro desafios reais de engenharia de dados corporativa em um único **Property Graph**:

| Pilar de Engenharia | Problema de Negócio Resolvido | Recursos Neo4j 5 & GDS Demonstrados |
| :--- | :--- | :--- |
| **1. Master Data Management (MDM)** | Unificação de registros fragmentados entre CRM, ERP legado e App Mobile em um único `:GoldenCustomer`. | `UNWIND $batch`, `MERGE` enxuto sobre constraints `IS UNIQUE`, **GDS Weakly Connected Components (WCC)**. |
| **2. Detecção de Anéis de Fraude Multi-Hop** | Identificação de conluio circular Segurado ↔ PII Compartilhado ↔ Clínica e fracionamento abaixo de alçada (*Smurfing* < R$ 5.000). | **Neo4j 5 Quantified Path Patterns (QPP)**, `shortestPath`, **GDS PageRank Centrality**. |
| **3. Data Lineage & Governança LGPD (DPO)** | *Blast-radius* de alterações de schema (`Postgres -> Airflow -> BigQuery -> Superset`) e detecção de vazamento de PII sem mascaramento. | Travessias limitadas `*1..8` com quantificador `NONE(...)` auditando propagação de PII até camadas `GOLD` e `BI_SERVING`. |
| **4. Hybrid GraphRAG (IA Auditável)** | Eliminação de alucinações em LLMs combinando busca semântica em laudos clínicos com evidências topológicas determinísticas de 2 hops. | **Neo4j 5 Native Vector Index (`cosine`)** via `db.index.vector.queryNodes` + expansão Cypher multi-hop. |

---

## Credencial Oficial Verificável

> **Certificação:** [Neo4j Certified Professional — Neo4j GraphAcademy](https://graphacademy.neo4j.com/c/12f017cd-fe07-46b6-a967-66e8eee8a8cf/)
> - **Profissional:** Enrique Rodrigues Martel ([Perfil Público GraphAcademy](https://graphacademy.neo4j.com/u/8489bd45-50cf-4c95-8355-aea373c6e359/))
> - **Verification ID:** `12f017cd-fe07-46b6-a967-66e8eee8a8cf` (Emitida em 22 de novembro de 2025)

---

## Arquitetura do Property Graph

<div align="center">
  <img src="./assets/property-graph-architecture.svg" alt="Arquitetura Property Graph Neo4j 5" width="100%" />
</div>

### Por que Neo4j (Index-Free Adjacency) vs. JOINs Recursivos em SQL?

Em bancos relacionais, cada salto adicional ($k$ hops) exige varreduras de índice $O(\log N)$ ou *hash joins* sobre tabelas associativas volumosas. No **Neo4j**, cada nó armazena ponteiros físicos diretos para suas arestas adjacentes (**Index-Free Adjacency**), tornando a travessia local $O(1)$ por relacionamento percorrido — independentemente do volume global da tabela, ideal para detecção de anéis em tempo real e análise de impacto em catálogos de linhagem complexos.

```mermaid
flowchart LR
    subgraph Sources["Fontes Corporativas & Lakehouse"]
        OLTP[("PostgreSQL OLTP\nClaims & Policyholders")]
        AF["Apache Airflow 3\nELT Orchestration"]
        BQ[("Google BigQuery\nBronze / Silver / Gold")]
    end

    subgraph Neo4jCore["Neo4j 5.26 Graph Intelligence Core"]
        CON["Schema Governance\nConstraints & Composite Indexes"]
        MDM["MDM Golden Record\nGDS WCC Resolution"]
        FRD["Fraud Ring Engine\nQuantified Path Patterns + PageRank"]
        LIN["LGPD Lineage Graph\nBlast-Radius & Masking Audit"]
        VEC["Native Vector Index\nHybrid GraphRAG 2-Hop"]
    end

    subgraph Serving["Consumo & Decisão"]
        API["FastAPI REST Service\nOpenAPI / Swagger"]
        LLM["Auditable LLM Prompt\nZero-Hallucination Grounding"]
        DPO["Compliance & DPO\nAudit Alerts"]
    end

    OLTP --> AF --> BQ
    BQ --> CON --> MDM & FRD & LIN & VEC
    MDM & FRD --> API
    LIN --> DPO
    VEC --> LLM
```

---

## Boas Práticas da Certificação Aplicadas em Código (`cypher/`)

Todos os módulos em [`./cypher/`](./cypher/) seguem rigorosamente os padrões de engenharia cobrados na certificação **Neo4j Certified Professional** e são auditados automaticamente pela suíte [`test_cypher_certification_best_practices.py`](./tests/test_cypher_certification_best_practices.py):

1. **[`01_schema_constraints_indexes.cypher`](./cypher/01_schema_constraints_indexes.cypher)** — Definição prévia de `UNIQUENESS CONSTRAINTS` (simples e compostas), índices `RANGE` seletivos, `FULLTEXT INDEX` para auditoria textual e **Neo4j 5 `VECTOR INDEX`** (`cosine`).
2. **[`02_idempotent_mdm_ingestion.cypher`](./cypher/02_idempotent_mdm_ingestion.cypher)** — Uso estrito de parâmetros (`UNWIND $policyholders AS row`) para reaproveitamento do *Query Plan Cache*, `MERGE` enxuto exclusivamente sobre a chave imutável + mutação em `ON CREATE SET` / `ON MATCH SET` (evitando operadores `Eager` e duplicatas), além de `CALL { ... } IN TRANSACTIONS OF 1000 ROWS` para cargas massivas sem exaustão de *Heap*.
3. **[`03_fraud_rings_and_analytics.cypher`](./cypher/03_fraud_rings_and_analytics.cypher)** — **Quantified Path Patterns (QPP)** nativos do Cypher moderno `((p1)-[:HAS_IDENTIFIER]->()<-[:HAS_IDENTIFIER]-(p2)){1,3}`, detecção de *Smurfing* abaixo do teto de auditoria manual (R$ 5.000) e explicabilidade com `shortestPath` limitado.
4. **[`04_data_lineage_lgpd_governance.cypher`](./cypher/04_data_lineage_lgpd_governance.cypher)** — Análise de impacto downstream em até 8 saltos e auditoria automatizada de **LGPD Art. 18** usando `NONE(n IN nodes(path) WHERE coalesce(n.pii_masked, false) = true)`.
5. **[`05_gds_algorithms_and_graphrag.cypher`](./cypher/05_gds_algorithms_and_graphrag.cypher)** — Projeção em catálogo do **Graph Data Science (`gds.graph.project`)**, clusterização **WCC**, centralidade **PageRank** e consulta híbrida **GraphRAG (`db.index.vector.queryNodes` + topologia 2-hop)**.

### Exemplo: Hybrid GraphRAG (Busca Vetorial + Topologia de Colusão em 1 Query Cypher)

```cypher
CALL db.index.vector.queryNodes('claim_narrative_embedding_idx', $top_k, $query_embedding)
YIELD node AS claim, score AS semantic_similarity
WHERE semantic_similarity >= $min_similarity
MATCH (claimant:Policyholder)-[:FILED_CLAIM]->(claim)-[:PERFORMED_BY]->(provider:HealthcareProvider)
OPTIONAL MATCH (claimant)-[:HAS_IDENTIFIER]->(pii:PIIIdentifier)<-[:HAS_IDENTIFIER]-(peer:Policyholder)
WHERE claimant <> peer
RETURN
  claim.claim_id                AS claim_id,
  round(semantic_similarity, 4) AS vector_score,
  claim.amount_brl              AS amount_brl,
  provider.trade_name           AS provider_name,
  collect(DISTINCT {
    peer_customer_id: peer.customer_id,
    shared_signal: pii.id_type
  })                            AS connected_ring_evidence
ORDER BY vector_score DESC;
```

---

## Como Executar (Zero-Config Demo, Testes & Docker Neo4j 5)

A arquitetura em [`src/neo4j_intelligence/`](./src/neo4j_intelligence/) possui **duplo motor**:
- **`Neo4jBoltRepository`**: Conector oficial **Neo4j Python Driver v5** com transações gerenciadas (`session.execute_write` / `session.execute_read`) para instâncias reais Neo4j 5 via protocolo Bolt (`bolt://localhost:7687`).
- **`PropertyGraphEngine`**: Motor determinístico em memória que permite validar instantaneamente todos os algoritmos (MDM WCC, Anéis de Fraude, PageRank, Linhagem LGPD e Hybrid GraphRAG) em pipelines de CI/CD ou avaliação rápida por recrutadores e líderes técnicos.

### 1. Executar Demonstração Executiva Instantânea & Suíte de Testes

```bash
# Instalar dependências em modo editável
pip install -e ".[dev]"

# Rodar a suíte completa de testes (Cypher Best Practices, MDM, Fraude, LGPD Lineage, GraphRAG & FastAPI)
PYTHONPATH=src pytest -v

# Executar o relatório executivo completo no terminal
PYTHONPATH=src python3 -m neo4j_intelligence.cli demo
```

### 2. Subir o Cluster Local Neo4j 5.26 (com APOC & Graph Data Science) + Popular via Bolt

```bash
# Iniciar Neo4j 5.26 (Browser em http://localhost:7474 | Bolt em bolt://localhost:7687)
docker compose up -d

# Aplicar constraints/índices do módulo 01 e sincronizar o grafo completo via Neo4j Driver v5
PYTHONPATH=src python3 -m neo4j_intelligence.cli seed \
  --uri bolt://localhost:7687 \
  --user neo4j \
  --password neo4j_enterprise_dev

# Subir a API REST FastAPI (Swagger UI disponível em http://localhost:8080/docs)
PYTHONPATH=src uvicorn neo4j_intelligence.api:app --port 8080
```

---

## Saída Real do Motor Analítico (`neo4j-intel demo`)

```text
[Graph Topology] Nodes: 47 | Relationships: 50

2. MASTER DATA MANAGEMENT (MDM) — GOLDEN CUSTOMER CLUSTERS (4 resolved)
   - GLD-0001 (Carlos Eduardo Mendes) | accounts=['CUST-1001', 'CUST-1002', 'CUST-1003'] | signals=['BANK_ACCOUNT', 'DEVICE_FP'] | confidence=99%
   - GLD-0002 (Fernanda Costa Lima)   | accounts=['CUST-2001', 'CUST-2002', 'CUST-2003'] | signals=['DEVICE_FP', 'PHONE']       | confidence=94%
   - GLD-0003 (Roberto Almeida Braga) | accounts=['CUST-3001', 'CUST-3002']               | signals=['BANK_ACCOUNT', 'PHONE']    | confidence=99%
   - GLD-0004 (Ana Beatriz Nogueira)  | accounts=['CUST-4001', 'CUST-4002']               | signals=['PHONE']                    | confidence=86%

3. MULTI-HOP FRAUD RING DETECTION (3 rings | Exposure: R$ 227,730.00)
   - [RING-001] SHARED_PII_PROVIDER_COLLUSION @ Instituto Ortopédico Horizonte Sul (PRV-901)
     Exposure: R$ 147,600.00 | Risk Score: 99.5/100 | Claims: ['CLM-8001', 'CLM-8002', 'CLM-8003']
   - [RING-002] SHARED_PII_PROVIDER_COLLUSION @ Vitalis HomeCare Equipamentos Médicos (PRV-903)
     Exposure: R$ 60,500.00  | Risk Score: 89.0/100 | Claims: ['CLM-8201', 'CLM-8202']
   - [RING-003] SUB_THRESHOLD_SMURFING_BROKER_RING @ Clínica Visão Laser Prime (PRV-902)
     Exposure: R$ 19,630.00  | Risk Score: 88.4/100 | Claims: ['CLM-8101', 'CLM-8102', 'CLM-8103', 'CLM-8104']

5. DATA LINEAGE & LGPD GOVERNANCE (Downstream Blast Radius: 7 assets | Unmasked PII Alerts: 2)
   - [LGPD ALERT] urn:bigquery:prod:gold_operations.adhoc_reimbursement_export (Layer=GOLD, Squad=Operations Analytics)
   - [LGPD ALERT] urn:superset:dashboard:painel_auditoria_externa_prestadores  (Layer=BI_SERVING, Squad=External Partner Ops)
```

---

## Estrutura do Repositório

```text
projeto-neo4j/
├── assets/                                     # Diagramas vetoriais SVG nativos (Banner Certificado & Property Graph Schema)
├── cypher/                                     # Módulos Cypher Neo4j 5 (Constraints, UNWIND Batch, QPP, Linhagem LGPD, GDS & Vector RAG)
├── src/neo4j_intelligence/
│   ├── models.py                               # Entidades imutáveis tipadas de domínio
│   ├── engine.py                               # Neo4j Python Driver v5 (execute_read/write) + In-Memory Property Graph Engine
│   ├── dataset.py                              # Dataset determinístico Saúde/Seguros + Catálogo Lakehouse Airflow/BigQuery
│   ├── analyzers.py                            # Algoritmos WCC MDM, Fraud Rings, PageRank, Linhagem LGPD e Hybrid GraphRAG
│   ├── cypher_loader.py                        # Parser e validador estático de boas práticas Neo4j Certified
│   ├── api.py                                  # Microsserviço FastAPI OpenAPI v3
│   └── cli.py                                  # CLI executiva (`demo` e `seed`)
├── tests/                                      # Suíte Pytest validando Cypher, algoritmos de grafo e contratos REST
├── docker-compose.yml                          # Neo4j 5.26 com plugins APOC & Graph Data Science pré-configurados
├── Makefile                                    # Automação de desenvolvimento e operação
└── pyproject.toml                              # Empacotamento PEP 621
```

---

## Autor

**Enrique Rodrigues Martel**
*Senior Data & AI Engineer • Neo4j Certified Professional • Founder @ [RAEVAN Tech Group](https://raevan.com.br)*

- **LinkedIn:** [linkedin.com/in/martelr](https://www.linkedin.com/in/martelr)
- **Certificado Oficial Neo4j:** [graphacademy.neo4j.com/c/12f017cd-fe07-46b6-a967-66e8eee8a8cf](https://graphacademy.neo4j.com/c/12f017cd-fe07-46b6-a967-66e8eee8a8cf/)
- **GitHub:** [@Martel-R](https://github.com/Martel-R)
