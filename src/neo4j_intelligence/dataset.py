from __future__ import annotations

import math
from neo4j_intelligence.engine import PropertyGraphEngine


def _normalize(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [round(v / norm, 6) for v in vec]


TOPIC_VECTORS: dict[str, list[float]] = {
    "orthopedic_implant_collusion": _normalize([0.92, 0.85, 0.12, 0.05, 0.78, 0.10, 0.04, 0.65]),
    "ophthalmic_laser_split_billing": _normalize([0.18, 0.22, 0.94, 0.88, 0.15, 0.76, 0.08, 0.40]),
    "homecare_phantom_equipment": _normalize([0.55, 0.14, 0.20, 0.16, 0.89, 0.82, 0.91, 0.35]),
    "routine_checkup_legitimate": _normalize([0.05, 0.10, 0.08, 0.90, 0.04, 0.12, 0.85, 0.92]),
}


def embed_query_text(query_text: str) -> list[float]:
    q = query_text.lower()
    acc = [0.05] * 8
    keyword_map = [
        (("ortoped", "prótese", "implante", "cirurgia", "orthopedic", "implant"), "orthopedic_implant_collusion"),
        (("oftalmo", "laser", "retina", "fracion", "smurf", "alçada", "split"), "ophthalmic_laser_split_billing"),
        (("home care", "homecare", "equipamento", "domiciliar", "ventilador"), "homecare_phantom_equipment"),
        (("consulta", "rotina", "exame", "checkup", "preventivo"), "routine_checkup_legitimate"),
    ]
    matched = False
    for keywords, key in keyword_map:
        if any(k in q for k in keywords):
            matched = True
            vec = TOPIC_VECTORS[key]
            acc = [a + b for a, b in zip(acc, vec)]
    if not matched:
        acc = list(TOPIC_VECTORS["orthopedic_implant_collusion"])
    return _normalize(acc)


def build_enterprise_graph() -> PropertyGraphEngine:
    """Build a deterministic enterprise Healthcare/Insurance + Data Platform graph.

    Includes:
    - Multi-source Policyholders requiring Master Data Management (MDM) entity resolution
    - 3 planted Fraud Rings (Shared PII Collusion, Smurfing below R$ 5,000 audit threshold,
      and Synthetic Multi-Account Identity Ring)
    - Legitimate baseline claims & providers
    - End-to-end Data Platform Lineage (OLTP -> Airflow 3 DAGs -> BigQuery Bronze/Silver/Gold -> Superset)
      with LGPD PII propagation and an intentional unmasked PII governance violation for DPO audit.
    """
    g = PropertyGraphEngine()

    # -------------------------------------------------------------------------
    # 1. Healthcare Providers & Brokers
    # -------------------------------------------------------------------------
    providers = [
        ("PRV-901", "Instituto Ortopédico Horizonte Sul", "Orthopedics & Implants", "São Paulo"),
        ("PRV-902", "Clínica Visão Laser Prime", "Ophthalmology", "Rio de Janeiro"),
        ("PRV-903", "Vitalis HomeCare Equipamentos Médicos", "Home Care", "Belo Horizonte"),
        ("PRV-100", "Hospital Santa Helena Rede Referenciada", "General Hospital", "São Paulo"),
        ("PRV-101", "Laboratório Diagnóstica Brasil", "Diagnostics", "Curitiba"),
    ]
    for pid, name, spec, city in providers:
        g.upsert_node(
            pid,
            ("HealthcareProvider",),
            {"provider_id": pid, "trade_name": name, "specialty": spec, "city": city},
        )

    brokers = [
        ("BRK-77", "Corretora Prime Saúde Corporativa", "SP"),
        ("BRK-12", "Aliança Benefícios & Seguros", "PR"),
    ]
    for bid, bname, uf in brokers:
        g.upsert_node(bid, ("Broker",), {"broker_id": bid, "name": bname, "state_uf": uf})

    # -------------------------------------------------------------------------
    # 2. Policyholders & Shared PII Signals (MDM + Fraud Ring Signals)
    # -------------------------------------------------------------------------
    policyholders = [
        # MDM Case 1 + Ring 1: Orthopaedic Implant Collusion (3 accounts sharing Bank/Device PII)
        ("CUST-1001", "Carlos Eduardo Mendes", "CRM_HEALTH", "SP", "HIGH"),
        ("CUST-1002", "C. E. Mendes Consultoria", "LEGACY_ERP", "SP", "HIGH"),
        ("CUST-1003", " Marcos Vinícius Andrade".strip(), "PORTAL_APP", "SP", "HIGH"),
        # Ring 2: Smurfing / Threshold Structuring below R$ 5,000 via Broker BRK-77 & PRV-902
        ("CUST-2001", "Fernanda Costa Lima", "PORTAL_APP", "RJ", "MEDIUM"),
        ("CUST-2002", "Rafael Costa Lima", "PORTAL_APP", "RJ", "MEDIUM"),
        ("CUST-2003", "Juliana Martins Rocha", "CRM_HEALTH", "RJ", "MEDIUM"),
        # MDM Case 2 + Ring 3: Synthetic HomeCare Ring (shared Phone + Bank Account)
        ("CUST-3001", "Roberto Almeida Braga", "LEGACY_ERP", "MG", "HIGH"),
        ("CUST-3002", "Roberto A. Braga ME", "CRM_HEALTH", "MG", "HIGH"),
        # Legitimate customers (including clean MDM duplicate across CRM & Mobile)
        ("CUST-4001", "Ana Beatriz Nogueira", "CRM_HEALTH", "PR", "LOW"),
        ("CUST-4002", "Ana B. Nogueira", "PORTAL_APP", "PR", "LOW"),
        ("CUST-5001", "Lucas Gabriel Ferreira", "PORTAL_APP", "SP", "LOW"),
        ("CUST-5002", "Patrícia Helena Souza", "CRM_HEALTH", "PR", "LOW"),
    ]
    for cid, name, src, uf, tier in policyholders:
        g.upsert_node(
            cid,
            ("Policyholder",),
            {
                "customer_id": cid,
                "full_name": name,
                "source_system": src,
                "state_uf": uf,
                "risk_tier": tier,
            },
        )

    pii_links = [
        # Ring 1 shared bank account & device fingerprint
        ("CUST-1001", "BANK_ACCOUNT", "sha256:bank_99a1f0", "CRITICAL"),
        ("CUST-1002", "BANK_ACCOUNT", "sha256:bank_99a1f0", "CRITICAL"),
        ("CUST-1002", "DEVICE_FP", "sha256:dev_77c8b2", "HIGH"),
        ("CUST-1003", "DEVICE_FP", "sha256:dev_77c8b2", "HIGH"),
        # Ring 2 shared phone between siblings + broker representation
        ("CUST-2001", "PHONE", "sha256:tel_2198877", "HIGH"),
        ("CUST-2002", "PHONE", "sha256:tel_2198877", "HIGH"),
        ("CUST-2002", "DEVICE_FP", "sha256:dev_rj_4410", "HIGH"),
        ("CUST-2003", "DEVICE_FP", "sha256:dev_rj_4410", "HIGH"),
        # Ring 3 shared refund bank account & phone
        ("CUST-3001", "BANK_ACCOUNT", "sha256:bank_mg_5501", "CRITICAL"),
        ("CUST-3002", "BANK_ACCOUNT", "sha256:bank_mg_5501", "CRITICAL"),
        ("CUST-3001", "PHONE", "sha256:tel_3199911", "HIGH"),
        ("CUST-3002", "PHONE", "sha256:tel_3199911", "HIGH"),
        # Clean MDM duplicate (Ana Beatriz in CRM + Mobile sharing verified CPF/Phone hash)
        ("CUST-4001", "PHONE", "sha256:tel_4197700", "HIGH"),
        ("CUST-4002", "PHONE", "sha256:tel_4197700", "HIGH"),
        # Standalone legitimate customers
        ("CUST-5001", "PHONE", "sha256:tel_1191234", "MEDIUM"),
        ("CUST-5002", "PHONE", "sha256:tel_4195678", "MEDIUM"),
    ]
    for cid, id_type, id_hash, sens in pii_links:
        pii_node_id = f"PII:{id_type}:{id_hash}"
        g.upsert_node(
            pii_node_id,
            ("PIIIdentifier",),
            {"id_type": id_type, "id_hash": id_hash, "sensitivity": sens},
        )
        g.add_relationship(cid, pii_node_id, "HAS_IDENTIFIER", {"verified": True})

    broker_links = [
        ("CUST-2001", "BRK-77"),
        ("CUST-2002", "BRK-77"),
        ("CUST-2003", "BRK-77"),
        ("CUST-4001", "BRK-12"),
        ("CUST-5001", "BRK-12"),
    ]
    for cid, bid in broker_links:
        g.add_relationship(cid, bid, "REPRESENTED_BY")

    # -------------------------------------------------------------------------
    # 3. Insurance Claims (with 8D Semantic Embeddings for Hybrid GraphRAG)
    # -------------------------------------------------------------------------
    claims = [
        # Ring 1: High-value Orthopedic Implant Reimbursement Collusion at PRV-901
        (
            "CLM-8001",
            "CUST-1001",
            "PRV-901",
            48500.00,
            "TUSS-30715016",
            "Reembolso cirúrgico de artroplastia e prótese ortopédica importada de titânio sem nota fiscal XML.",
            "UNDER_REVIEW",
            TOPIC_VECTORS["orthopedic_implant_collusion"],
        ),
        (
            "CLM-8002",
            "CUST-1002",
            "PRV-901",
            52900.00,
            "TUSS-30715016",
            "Cirurgia ortopédica reconstrutiva com implante de prótese especial bilateral em regime de reembolso.",
            "UNDER_REVIEW",
            TOPIC_VECTORS["orthopedic_implant_collusion"],
        ),
        (
            "CLM-8003",
            "CUST-1003",
            "PRV-901",
            46200.00,
            "TUSS-30715024",
            "Implante ortopédico espinhal de alto custo submetido via dispositivo compartilhado no mesmo prestador.",
            "FLAGGED",
            TOPIC_VECTORS["orthopedic_implant_collusion"],
        ),
        # Ring 2: Smurfing / Structuring just below R$ 5,000 manual audit threshold at PRV-902 via BRK-77
        (
            "CLM-8101",
            "CUST-2001",
            "PRV-902",
            4890.00,
            "TUSS-30307015",
            "Procedimento oftalmológico fotocoagulação a laser fracionado abaixo da alçada de auditoria médica.",
            "APPROVED_AUTO",
            TOPIC_VECTORS["ophthalmic_laser_split_billing"],
        ),
        (
            "CLM-8102",
            "CUST-2001",
            "PRV-902",
            4950.00,
            "TUSS-30307015",
            "Segunda sessão oftalmológica laser retiniano faturada separadamente em intervalo de 48h.",
            "APPROVED_AUTO",
            TOPIC_VECTORS["ophthalmic_laser_split_billing"],
        ),
        (
            "CLM-8103",
            "CUST-2002",
            "PRV-902",
            4920.00,
            "TUSS-30307015",
            "Reembolso oftalmológico laser bilateral abaixo do teto automático de R$ 5.000.",
            "APPROVED_AUTO",
            TOPIC_VECTORS["ophthalmic_laser_split_billing"],
        ),
        (
            "CLM-8104",
            "CUST-2003",
            "PRV-902",
            4870.00,
            "TUSS-30307015",
            "Procedimento a laser oftalmológico com faturamento estruturado via corretora corporativa.",
            "UNDER_REVIEW",
            TOPIC_VECTORS["ophthalmic_laser_split_billing"],
        ),
        # Ring 3: HomeCare Equipment Phantom Billing at PRV-903
        (
            "CLM-8201",
            "CUST-3001",
            "PRV-903",
            29400.00,
            "TUSS-50000470",
            "Locação mensal de ventilador mecânico domiciliar home care e monitor multiparamétrico.",
            "UNDER_REVIEW",
            TOPIC_VECTORS["homecare_phantom_equipment"],
        ),
        (
            "CLM-8202",
            "CUST-3002",
            "PRV-903",
            31100.00,
            "TUSS-50000470",
            "Faturamento duplicado de equipamentos médicos home care vinculados à mesma conta bancária.",
            "FLAGGED",
            TOPIC_VECTORS["homecare_phantom_equipment"],
        ),
        # Legitimate baseline claims
        (
            "CLM-9001",
            "CUST-4001",
            "PRV-101",
            420.00,
            "TUSS-40304361",
            "Exames laboratoriais preventivos de rotina anual e hemograma completo.",
            "PAID",
            TOPIC_VECTORS["routine_checkup_legitimate"],
        ),
        (
            "CLM-9002",
            "CUST-5001",
            "PRV-100",
            1150.00,
            "TUSS-10101012",
            "Consulta clínica especializada e checkup cardiológico preventivo na rede referenciada.",
            "PAID",
            TOPIC_VECTORS["routine_checkup_legitimate"],
        ),
    ]
    for clm_id, cust_id, prv_id, amount, tuss, summary, status, emb in claims:
        g.upsert_node(
            clm_id,
            ("InsuranceClaim",),
            {
                "claim_id": clm_id,
                "amount_brl": amount,
                "procedure_code": tuss,
                "clinical_summary": summary,
                "status": status,
                "embedding": emb,
            },
        )
        g.add_relationship(cust_id, clm_id, "FILED_CLAIM")
        g.add_relationship(clm_id, prv_id, "PERFORMED_BY")

    # -------------------------------------------------------------------------
    # 4. Enterprise Data Lineage & LGPD Governance Graph
    #    (Postgres OLTP -> Airflow 3 DAG -> BigQuery Bronze/Silver/Gold -> Superset)
    # -------------------------------------------------------------------------
    lineage_assets = [
        (
            "urn:oltp:postgres:claims_core.policyholders",
            ("DataAsset", "SourceTable"),
            {
                "urn": "urn:oltp:postgres:claims_core.policyholders",
                "layer": "SOURCE_OLTP",
                "owner_squad": "Core Insurance Engineering",
                "contains_pii": True,
                "pii_masked": False,
                "pii_categories": ("CPF", "FULL_NAME", "BANK_ACCOUNT", "PHONE"),
            },
        ),
        (
            "urn:airflow:dag:dag_ingest_claims_lakehouse_hourly",
            ("DataAsset", "PipelineJob"),
            {
                "urn": "urn:airflow:dag:dag_ingest_claims_lakehouse_hourly",
                "job_id": "dag_ingest_claims_lakehouse_hourly",
                "layer": "ORCHESTRATION",
                "owner_squad": "Data Platform & ETL",
                "contains_pii": True,
                "pii_masked": False,
            },
        ),
        (
            "urn:bigquery:prod:bronze_insurance.raw_policyholders",
            ("DataAsset", "BigQueryTable"),
            {
                "urn": "urn:bigquery:prod:bronze_insurance.raw_policyholders",
                "layer": "BRONZE",
                "owner_squad": "Data Platform & ETL",
                "contains_pii": True,
                "pii_masked": False,
            },
        ),
        # Compliant Silver -> Gold branch (SHA-256 tokenization & Dynamic Data Masking applied)
        (
            "urn:bigquery:prod:silver_insurance.dim_customer_masked",
            ("DataAsset", "BigQueryTable"),
            {
                "urn": "urn:bigquery:prod:silver_insurance.dim_customer_masked",
                "layer": "SILVER",
                "owner_squad": "Data Governance & MDM",
                "contains_pii": True,
                "pii_masked": True,
            },
        ),
        (
            "urn:bigquery:prod:gold_analytics.mart_actuarial_loss_ratio",
            ("DataAsset", "BigQueryTable"),
            {
                "urn": "urn:bigquery:prod:gold_analytics.mart_actuarial_loss_ratio",
                "layer": "GOLD",
                "owner_squad": "Actuarial BI",
                "contains_pii": False,
                "pii_masked": True,
            },
        ),
        (
            "urn:superset:dashboard:exec_sinistralidade_mensal",
            ("DataAsset", "BIDashboard"),
            {
                "urn": "urn:superset:dashboard:exec_sinistralidade_mensal",
                "layer": "BI_SERVING",
                "owner_squad": "Executive Analytics",
                "contains_pii": False,
                "pii_masked": True,
            },
        ),
        # Non-compliant Ad-Hoc branch (exposes raw PII into Gold & External BI without masking!)
        (
            "urn:bigquery:prod:gold_operations.adhoc_reimbursement_export",
            ("DataAsset", "BigQueryTable"),
            {
                "urn": "urn:bigquery:prod:gold_operations.adhoc_reimbursement_export",
                "layer": "GOLD",
                "owner_squad": "Operations Analytics",
                "contains_pii": True,
                "pii_masked": False,
            },
        ),
        (
            "urn:superset:dashboard:painel_auditoria_externa_prestadores",
            ("DataAsset", "BIDashboard"),
            {
                "urn": "urn:superset:dashboard:painel_auditoria_externa_prestadores",
                "layer": "BI_SERVING",
                "owner_squad": "External Partner Ops",
                "contains_pii": True,
                "pii_masked": False,
            },
        ),
    ]
    for urn, labels, props in lineage_assets:
        g.upsert_node(urn, labels, props)

    lineage_edges = [
        ("urn:oltp:postgres:claims_core.policyholders", "urn:airflow:dag:dag_ingest_claims_lakehouse_hourly", "INGESTED_BY"),
        ("urn:airflow:dag:dag_ingest_claims_lakehouse_hourly", "urn:bigquery:prod:bronze_insurance.raw_policyholders", "PRODUCES"),
        ("urn:bigquery:prod:bronze_insurance.raw_policyholders", "urn:bigquery:prod:silver_insurance.dim_customer_masked", "TRANSFORMS_INTO"),
        ("urn:bigquery:prod:silver_insurance.dim_customer_masked", "urn:bigquery:prod:gold_analytics.mart_actuarial_loss_ratio", "TRANSFORMS_INTO"),
        ("urn:bigquery:prod:gold_analytics.mart_actuarial_loss_ratio", "urn:superset:dashboard:exec_sinistralidade_mensal", "FEEDS_DASHBOARD"),
        # Unmasked lineage leak path (detectable by Cypher 04 & DPO Governance Analyzer)
        ("urn:bigquery:prod:bronze_insurance.raw_policyholders", "urn:bigquery:prod:gold_operations.adhoc_reimbursement_export", "TRANSFORMS_INTO"),
        ("urn:bigquery:prod:gold_operations.adhoc_reimbursement_export", "urn:superset:dashboard:painel_auditoria_externa_prestadores", "FEEDS_DASHBOARD"),
    ]
    for src, dst, rtype in lineage_edges:
        g.add_relationship(src, dst, rtype)

    return g
