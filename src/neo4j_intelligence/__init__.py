"""Neo4j Graph Intelligence Platform.

Enterprise showcase of Graph Data Engineering, Master Data Management (MDM),
Fraud Ring Detection, LGPD Data Lineage Governance, and Hybrid GraphRAG.

Author: Enrique Rodrigues Martel (Neo4j Certified Professional)
Verification ID: 12f017cd-fe07-46b6-a967-66e8eee8a8cf
"""

from neo4j_intelligence.analyzers import GraphIntelligenceService
from neo4j_intelligence.dataset import build_enterprise_graph
from neo4j_intelligence.engine import Neo4jBoltRepository, PropertyGraphEngine

__all__ = [
    "GraphIntelligenceService",
    "Neo4jBoltRepository",
    "PropertyGraphEngine",
    "build_enterprise_graph",
]
__version__ = "1.0.0"
