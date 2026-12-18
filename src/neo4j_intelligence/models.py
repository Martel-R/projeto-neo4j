from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class GraphNode:
    node_id: str
    labels: tuple[str, ...]
    properties: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class GraphRelationship:
    rel_id: str
    rel_type: str
    start_node_id: str
    end_node_id: str
    properties: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class GoldenCustomerCluster:
    golden_id: str
    canonical_name: str
    merged_customer_ids: tuple[str, ...]
    shared_signals: tuple[str, ...]
    source_systems: tuple[str, ...]
    confidence_score: float


@dataclass(frozen=True)
class FraudRingFinding:
    ring_id: str
    pattern_type: str
    focal_provider_id: str
    focal_provider_name: str
    involved_policyholders: tuple[str, ...]
    shared_pii_types: tuple[str, ...]
    claim_ids: tuple[str, ...]
    total_exposure_brl: float
    risk_score: float
    audit_explanation: str


@dataclass(frozen=True)
class PageRankEntry:
    node_id: str
    label: str
    display_name: str
    score: float


@dataclass(frozen=True)
class LineageImpactItem:
    urn: str
    asset_class: str
    layer: str
    owner_squad: str
    contains_pii: bool
    pii_masked: bool
    hop_distance: int
    lineage_path: tuple[str, ...]


@dataclass(frozen=True)
class LgpdGovernanceViolation:
    origin_urn: str
    pii_categories: tuple[str, ...]
    unmasked_target_urn: str
    target_layer: str
    accountable_squad: str
    lineage_chain: tuple[str, ...]


@dataclass(frozen=True)
class GraphRAGHit:
    claim_id: str
    vector_similarity: float
    amount_brl: float
    clinical_summary: str
    claimant_id: str
    provider_id: str
    provider_name: str
    connected_ring_peers: tuple[str, ...]
    shared_signals: tuple[str, ...]


@dataclass(frozen=True)
class GraphRAGContextResult:
    query_text: str
    hits: tuple[GraphRAGHit, ...]
    grounded_context_prompt: str
