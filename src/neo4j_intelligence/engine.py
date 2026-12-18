from __future__ import annotations

import math
from collections import defaultdict
from typing import Any

from neo4j_intelligence.cypher_loader import default_cypher_dir, split_cypher_statements
from neo4j_intelligence.models import GraphNode, GraphRelationship


class PropertyGraphEngine:
    """Deterministic in-memory Property Graph supporting labels, typed edges & vector index."""

    def __init__(self) -> None:
        self._nodes: dict[str, GraphNode] = {}
        self._relationships: list[GraphRelationship] = []
        self._out_adj: dict[str, list[GraphRelationship]] = defaultdict(list)
        self._in_adj: dict[str, list[GraphRelationship]] = defaultdict(list)

    @property
    def node_count(self) -> int:
        return len(self._nodes)

    @property
    def relationship_count(self) -> int:
        return len(self._relationships)

    def upsert_node(
        self,
        node_id: str,
        labels: tuple[str, ...],
        properties: dict[str, Any] | None = None,
    ) -> GraphNode:
        existing = self._nodes.get(node_id)
        merged_labels = tuple(dict.fromkeys((existing.labels if existing else ()) + labels))
        merged_props = dict(existing.properties) if existing else {}
        if properties:
            merged_props.update(properties)
        node = GraphNode(node_id=node_id, labels=merged_labels, properties=merged_props)
        self._nodes[node_id] = node
        return node

    def add_relationship(
        self,
        start_node_id: str,
        end_node_id: str,
        rel_type: str,
        properties: dict[str, Any] | None = None,
    ) -> GraphRelationship:
        if start_node_id not in self._nodes or end_node_id not in self._nodes:
            raise KeyError(f"Both endpoints must exist: {start_node_id} -> {end_node_id}")
        rel_id = f"REL-{len(self._relationships) + 1:05d}"
        rel = GraphRelationship(
            rel_id=rel_id,
            rel_type=rel_type,
            start_node_id=start_node_id,
            end_node_id=end_node_id,
            properties=dict(properties or {}),
        )
        self._relationships.append(rel)
        self._out_adj[start_node_id].append(rel)
        self._in_adj[end_node_id].append(rel)
        return rel

    def get_node(self, node_id: str) -> GraphNode | None:
        return self._nodes.get(node_id)

    def all_nodes(self) -> list[GraphNode]:
        return list(self._nodes.values())

    def all_relationships(self) -> list[GraphRelationship]:
        return list(self._relationships)

    def nodes_by_label(self, label: str) -> list[GraphNode]:
        return [n for n in self._nodes.values() if label in n.labels]

    def outgoing(self, node_id: str, rel_types: set[str] | None = None) -> list[GraphRelationship]:
        rels = self._out_adj.get(node_id, [])
        if rel_types is None:
            return list(rels)
        return [r for r in rels if r.rel_type in rel_types]

    def incoming(self, node_id: str, rel_types: set[str] | None = None) -> list[GraphRelationship]:
        rels = self._in_adj.get(node_id, [])
        if rel_types is None:
            return list(rels)
        return [r for r in rels if r.rel_type in rel_types]

    def vector_query_nodes(
        self,
        label: str,
        embedding_prop: str,
        query_vector: list[float],
        top_k: int = 3,
        min_similarity: float = 0.35,
    ) -> list[tuple[GraphNode, float]]:
        q_norm = math.sqrt(sum(x * x for x in query_vector)) or 1.0
        scored: list[tuple[GraphNode, float]] = []
        for node in self.nodes_by_label(label):
            vec = node.properties.get(embedding_prop)
            if not isinstance(vec, (list, tuple)) or len(vec) != len(query_vector):
                continue
            v_norm = math.sqrt(sum(x * x for x in vec)) or 1.0
            cosine = sum(a * b for a, b in zip(query_vector, vec)) / (q_norm * v_norm)
            if cosine >= min_similarity:
                scored.append((node, round(cosine, 4)))
        scored.sort(key=lambda item: (-item[1], item[0].node_id))
        return scored[:top_k]


class Neo4jBoltRepository:
    """Production-ready Neo4j v5 Driver adapter following Certified Professional patterns.

    Uses explicit managed transactions (`execute_write` / `execute_read`), parameterized
    `UNWIND $batch` upserts, and schema constraint initialization before data ingestion.
    """

    def __init__(self, uri: str, user: str, password: str, database: str = "neo4j") -> None:
        from neo4j import GraphDatabase

        self._database = database
        self._driver = GraphDatabase.driver(uri, auth=(user, password))

    def close(self) -> None:
        self._driver.close()

    def __enter__(self) -> Neo4jBoltRepository:
        return self

    def __exit__(self, exc_type: Any, exc: Any, tb: Any) -> None:
        self.close()

    def verify_connectivity(self) -> bool:
        self._driver.verify_connectivity()
        return True

    def apply_schema(self) -> int:
        schema_file = default_cypher_dir() / "01_schema_constraints_indexes.cypher"
        statements = split_cypher_statements(schema_file.read_text(encoding="utf-8"))
        with self._driver.session(database=self._database) as session:
            for stmt in statements:
                session.execute_write(lambda tx, q=stmt: tx.run(q).consume())
        return len(statements)

    def sync_from_engine(self, engine: PropertyGraphEngine) -> dict[str, int]:
        nodes_payload = [
            {
                "node_id": n.node_id,
                "primary_label": n.labels[0],
                "props": {
                    k: (list(v) if isinstance(v, tuple) else v)
                    for k, v in n.properties.items()
                },
            }
            for n in engine.all_nodes()
        ]
        rels_payload = [
            {
                "start_id": r.start_node_id,
                "end_id": r.end_node_id,
                "rel_type": r.rel_type,
                "props": r.properties,
            }
            for r in engine.all_relationships()
        ]

        with self._driver.session(database=self._database) as session:
            by_label: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for item in nodes_payload:
                by_label[item["primary_label"]].append(item)

            for label, batch in by_label.items():
                cypher = (
                    f"UNWIND $batch AS row "
                    f"MERGE (n:`{label}` {{_graph_id: row.node_id}}) "
                    f"SET n += row.props"
                )
                session.execute_write(lambda tx, q=cypher, b=batch: tx.run(q, batch=b).consume())

            by_rel: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for item in rels_payload:
                by_rel[item["rel_type"]].append(item)

            for rel_type, batch in by_rel.items():
                cypher = (
                    f"UNWIND $batch AS row "
                    f"MATCH (a {{_graph_id: row.start_id}}), (b {{_graph_id: row.end_id}}) "
                    f"MERGE (a)-[r:`{rel_type}`]->(b) "
                    f"SET r += row.props"
                )
                session.execute_write(lambda tx, q=cypher, b=batch: tx.run(q, batch=b).consume())

        return {"nodes_synced": len(nodes_payload), "relationships_synced": len(rels_payload)}
