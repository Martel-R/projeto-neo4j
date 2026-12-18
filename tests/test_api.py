from __future__ import annotations

from fastapi.testclient import TestClient

from neo4j_intelligence.api import app

client = TestClient(app)


def test_health_endpoint_exposes_verified_neo4j_certification() -> None:
    resp = client.get("/health")
    assert resp.status_code == 200
    body = resp.json()
    assert body["status"] == "ok"
    assert body["certification"]["verification_id"] == "12f017cd-fe07-46b6-a967-66e8eee8a8cf"
    assert body["graph_metrics"]["nodes"] >= 35


def test_fraud_mdm_lineage_and_graphrag_api_endpoints() -> None:
    mdm_resp = client.get("/api/v1/mdm/golden-customers")
    assert mdm_resp.status_code == 200
    assert mdm_resp.json()["count"] == 4

    fraud_resp = client.get("/api/v1/fraud/rings")
    assert fraud_resp.status_code == 200
    assert fraud_resp.json()["ring_count"] == 3
    assert fraud_resp.json()["total_exposure_brl"] == 227730.00

    lgpd_resp = client.get("/api/v1/lineage/lgpd-violations")
    assert lgpd_resp.status_code == 200
    assert lgpd_resp.json()["violation_count"] == 2

    rag_resp = client.post(
        "/api/v1/graphrag/retrieve",
        json={"query": "procedimento oftalmológico laser fracionado abaixo da alçada", "top_k": 2},
    )
    assert rag_resp.status_code == 200
    hits = rag_resp.json()["hits"]
    assert len(hits) == 2
    assert hits[0]["provider_id"] == "PRV-902"
