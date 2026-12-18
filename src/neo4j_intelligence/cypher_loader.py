from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class CypherScriptAudit:
    filename: str
    statement_count: int
    uses_parameters: bool
    has_unbounded_variable_path: bool
    has_Balanced_delimiters: bool
    detected_features: tuple[str, ...]


def default_cypher_dir() -> Path:
    return Path(__file__).resolve().parents[2] / "cypher"


def load_cypher_scripts(cypher_dir: Path | None = None) -> dict[str, str]:
    target = cypher_dir or default_cypher_dir()
    scripts: dict[str, str] = {}
    for path in sorted(target.glob("*.cypher")):
        scripts[path.name] = path.read_text(encoding="utf-8")
    return scripts


def split_cypher_statements(script_text: str) -> list[str]:
    cleaned_lines = [
        line for line in script_text.splitlines() if not line.strip().startswith("//")
    ]
    cleaned = "\n".join(cleaned_lines)
    return [stmt.strip() for stmt in cleaned.split(";") if stmt.strip()]


def _has_balanced_delimiters(text: str) -> bool:
    pairs = {")": "(", "]": "[", "}": "{"}
    stack: list[str] = []
    in_single = False
    in_backtick = False
    for ch in text:
        if ch == "'" and not in_backtick:
            in_single = not in_single
            continue
        if ch == "`" and not in_single:
            in_backtick = not in_backtick
            continue
        if in_single or in_backtick:
            continue
        if ch in "([{":
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack[-1] != pairs[ch]:
                return False
            stack.pop()
    return not stack and not in_single and not in_backtick


def audit_cypher_script(filename: str, script_text: str) -> CypherScriptAudit:
    statements = split_cypher_statements(script_text)
    uses_params = bool(re.search(r"\$[a-zA-Z_][a-zA-Z0-9_]*", script_text))
    # Neo4j certification best practice: never run unbounded [*] without upper bound
    unbounded = bool(re.search(r"\[\s*\*\s*(?:\.\.\s*)?\]", script_text))

    features: list[str] = []
    feature_patterns = {
        "UNIQUENESS_CONSTRAINT": r"CREATE\s+CONSTRAINT\b.*IS\s+UNIQUE",
        "COMPOSITE_OR_RANGE_INDEX": r"CREATE\s+INDEX\b",
        "FULLTEXT_INDEX": r"CREATE\s+FULLTEXT\s+INDEX\b",
        "VECTOR_INDEX_NEO4J5": r"CREATE\s+VECTOR\s+INDEX\b",
        "UNWIND_BATCHING": r"\bUNWIND\s+\$",
        "IN_TRANSACTIONS_BATCH": r"\bIN\s+TRANSACTIONS\s+OF\b",
        "QUANTIFIED_PATH_PATTERNS": r"\)\{\d+,\d+\}",
        "SHORTEST_PATH": r"\bshortestPath\s*\(",
        "GDS_ALGORITHMS": r"\bgds\.(?:graph\.project|wcc|pageRank)\b",
        "HYBRID_GRAPHRAG_VECTOR": r"\bdb\.index\.vector\.queryNodes\b",
        "BOUNDED_LINEAGE_TRAVERSAL": r"\*1\.\.8\]",
        "PREDICATE_QUANTIFIER_NONE": r"\bNONE\s*\(",
    }
    for name, pattern in feature_patterns.items():
        if re.search(pattern, script_text, flags=re.IGNORECASE | re.DOTALL):
            features.append(name)

    return CypherScriptAudit(
        filename=filename,
        statement_count=len(statements),
        uses_parameters=uses_params,
        has_unbounded_variable_path=unbounded,
        has_Balanced_delimiters=_has_balanced_delimiters(script_text),
        detected_features=tuple(features),
    )
