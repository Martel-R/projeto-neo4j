from __future__ import annotations

from dataclasses import asdict
from typing import Any
from urllib.parse import unquote

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from neo4j_intelligence.analyzers import GraphIntelligenceService

app = FastAPI(
    title="Neo4j Graph Intelligence Platform API",
    description=(
        "Enterprise MDM Entity Resolution, Multi-Hop Fraud Ring Detection, "
        "LGPD Data Lineage Governance & Hybrid GraphRAG built by Enrique Rodrigues Martel "
        "(Neo4j Certified Professional — ID 12f017cd-fe07-46b6-a967-66e8eee8a8cf)."
    ),
    version="1.0.0",
)

service = GraphIntelligenceService()


class GraphRAGQueryRequest(BaseModel):
    query: str = Field(..., min_length=3, examples=["auditoria de prótese ortopédica e implantes em reembolso"])
    top_k: int = Field(default=3, ge=1, le=10)


@app.get("/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "certification": {
            "title": "Neo4j Certified Professional",
            "holder": "Enrique Rodrigues Martel",
            "verification_id": "12f017cd-fe07-46b6-a967-66e8eee8a8cf",
            "verification_url": "https://graphacademy.neo4j.com/c/12f017cd-fe07-46b6-a967-66e8eee8a8cf/",
        },
        "graph_metrics": {
            "nodes": service.engine.node_count,
            "relationships": service.engine.relationship_count,
        },
    }


@app.get("/api/v1/mdm/golden-customers")
def list_golden_customers() -> dict[str, Any]:
    clusters = [asdict(c) for c in service.resolve_mdm_golden_customers()]
    return {"count": len(clusters), "golden_clusters": clusters}


@app.get("/api/v1/fraud/rings")
def list_fraud_rings() -> dict[str, Any]:
    rings = service.detect_fraud_rings()
    total_exposure = round(sum(r.total_exposure_brl for r in rings), 2)
    return {
        "ring_count": len(rings),
        "total_exposure_brl": total_exposure,
        "findings": [asdict(r) for r in rings],
    }


@app.get("/api/v1/gds/pagerank")
def top_pagerank_hubs(top_n: int = 8) -> dict[str, Any]:
    entries = [asdict(e) for e in service.compute_risk_pagerank(top_n=top_n)]
    return {"top_hubs": entries}


@app.get("/api/v1/lineage/impact")
def lineage_impact(source_urn: str = "urn:oltp:postgres:claims_core.policyholders") -> dict[str, Any]:
    decoded = unquote(source_urn)
    items = service.analyze_lineage_impact(decoded)
    if not items:
        raise HTTPException(status_code=404, detail=f"No lineage asset or downstream dependencies for {decoded}")
    return {
        "source_urn": decoded,
        "impacted_count": len(items),
        "downstream_assets": [asdict(i) for i in items],
    }


@app.get("/api/v1/lineage/lgpd-violations")
def lgpd_violations() -> dict[str, Any]:
    violations = [asdict(v) for v in service.audit_lgpd_unmasked_pii()]
    return {"violation_count": len(violations), "violations": violations}


@app.post("/api/v1/graphrag/retrieve")
def graphrag_retrieve(payload: GraphRAGQueryRequest) -> dict[str, Any]:
    res = service.hybrid_graphrag_retrieve(payload.query, top_k=payload.top_k)
    return asdict(res)
