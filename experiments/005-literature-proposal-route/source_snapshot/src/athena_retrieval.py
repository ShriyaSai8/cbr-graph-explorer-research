"""Deterministic lexical and bounded-graph retrieval over local Athena SNOMED."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Iterable

import psycopg
from psycopg.rows import dict_row


DEFAULT_DSN = "dbname=cbr_athena"


@dataclass(frozen=True)
class TraversalRule:
    relationship_id: str
    status: str
    weight: float


class AthenaRetriever:
    def __init__(self, dsn: str = DEFAULT_DSN):
        self.dsn = dsn

    def _connect(self):
        return psycopg.connect(self.dsn, row_factory=dict_row)

    def search_concepts(self, query: str, limit: int = 20) -> list[dict[str, Any]]:
        """Rank exact names/codes first, then synonyms and trigram matches."""
        query = query.strip()
        if not query:
            return []
        sql = """
        WITH candidates AS (
          SELECT c.concept_id, c.concept_name, c.concept_code, c.domain_id,
                 c.concept_class_id, c.standard_concept,
                 CASE
                   WHEN lower(c.concept_name) = lower(%(query)s) THEN 1.00
                   WHEN c.concept_code = %(query)s THEN 1.00
                   ELSE similarity(lower(c.concept_name), lower(%(query)s))
                 END AS score,
                 CASE
                   WHEN lower(c.concept_name) = lower(%(query)s) THEN 'EXACT_NAME'
                   WHEN c.concept_code = %(query)s THEN 'EXACT_CODE'
                   ELSE 'LEXICAL_NAME'
                 END AS match_type,
                 c.concept_name AS matched_term
          FROM cbr_snomed.concept c
          WHERE coalesce(c.invalid_reason, '') = ''
            AND (lower(c.concept_name) = lower(%(query)s)
             OR c.concept_code = %(query)s
             OR lower(c.concept_name) %% lower(%(query)s))
          UNION ALL
          SELECT c.concept_id, c.concept_name, c.concept_code, c.domain_id,
                 c.concept_class_id, c.standard_concept,
                 CASE WHEN lower(s.concept_synonym_name) = lower(%(query)s)
                      THEN 0.99
                      ELSE similarity(lower(s.concept_synonym_name), lower(%(query)s)) * 0.97
                 END AS score,
                 CASE WHEN lower(s.concept_synonym_name) = lower(%(query)s)
                      THEN 'EXACT_SYNONYM' ELSE 'LEXICAL_SYNONYM' END AS match_type,
                 s.concept_synonym_name AS matched_term
          FROM cbr_snomed.concept_synonym s
          JOIN cbr_snomed.concept c USING (concept_id)
          WHERE coalesce(c.invalid_reason, '') = ''
            AND (lower(s.concept_synonym_name) = lower(%(query)s)
             OR lower(s.concept_synonym_name) %% lower(%(query)s))
        ), ranked AS (
          SELECT *, row_number() OVER (PARTITION BY concept_id ORDER BY score DESC) AS rn
          FROM candidates
        )
        SELECT concept_id, concept_name, concept_code, domain_id,
               concept_class_id, standard_concept, round(score::numeric, 4) AS score,
               match_type, matched_term
        FROM ranked WHERE rn = 1
        ORDER BY score DESC, concept_name
        LIMIT %(limit)s
        """
        with self._connect() as conn:
            return list(conn.execute(sql, {"query": query, "limit": limit}).fetchall())

    def get_concepts(self, concept_ids: Iterable[int]) -> dict[int, dict[str, Any]]:
        ids = sorted({int(value) for value in concept_ids})
        if not ids:
            return {}
        sql = """
        SELECT concept_id, concept_name, concept_code, domain_id,
               concept_class_id, standard_concept
        FROM cbr_snomed.concept
        WHERE concept_id = ANY(%s) AND coalesce(invalid_reason, '') = ''
        """
        with self._connect() as conn:
            rows = conn.execute(sql, (ids,)).fetchall()
        return {row["concept_id"]: row for row in rows}

    def traverse_to_targets(
        self,
        seed_ids: Iterable[int],
        target_ids: Iterable[int],
        rules: Iterable[TraversalRule],
        max_hops: int = 2,
    ) -> list[dict[str, Any]]:
        """Follow allowed outgoing relationships and retain target-ending paths."""
        seeds = sorted({int(value) for value in seed_ids})
        targets = {int(value) for value in target_ids}
        rule_map = {rule.relationship_id: rule for rule in rules}
        if not seeds or not targets or not rule_map or max_hops < 1:
            return []

        paths = [
            {"seed_concept_id": seed, "current": seed, "steps": [], "visited": {seed}}
            for seed in seeds
        ]
        matches: list[dict[str, Any]] = []
        all_ids = set(seeds) | targets

        with self._connect() as conn:
            for hop in range(1, max_hops + 1):
                frontier = sorted({path["current"] for path in paths})
                if not frontier:
                    break
                edges = conn.execute(
                    """
                    SELECT r.concept_id_1, r.concept_id_2, r.relationship_id
                    FROM cbr_snomed.concept_relationship r
                    JOIN cbr_snomed.concept destination
                      ON destination.concept_id = r.concept_id_2
                     AND coalesce(destination.invalid_reason, '') = ''
                    WHERE r.concept_id_1 = ANY(%s) AND r.relationship_id = ANY(%s)
                    """,
                    (frontier, list(rule_map)),
                ).fetchall()
                by_source: dict[int, list[dict[str, Any]]] = defaultdict(list)
                for edge in edges:
                    by_source[edge["concept_id_1"]].append(edge)

                next_paths = []
                for path in paths:
                    for edge in by_source.get(path["current"], []):
                        destination = edge["concept_id_2"]
                        if destination in path["visited"]:
                            continue
                        rule = rule_map[edge["relationship_id"]]
                        step = {
                            "from_concept_id": edge["concept_id_1"],
                            "relationship_id": edge["relationship_id"],
                            "to_concept_id": destination,
                            "policy_status": rule.status,
                            "relationship_weight": rule.weight,
                        }
                        new_path = {
                            "seed_concept_id": path["seed_concept_id"],
                            "current": destination,
                            "steps": path["steps"] + [step],
                            "visited": path["visited"] | {destination},
                        }
                        all_ids.add(destination)
                        if destination in targets:
                            matches.append(
                                {
                                    "seed_concept_id": path["seed_concept_id"],
                                    "target_concept_id": destination,
                                    "hop_count": hop,
                                    "path_weight": round(
                                        min(s["relationship_weight"] for s in new_path["steps"]), 4
                                    ),
                                    "steps": new_path["steps"],
                                }
                            )
                        next_paths.append(new_path)
                paths = next_paths

        concepts = self.get_concepts(all_ids)
        for match in matches:
            match["seed_concept"] = concepts.get(match["seed_concept_id"])
            match["target_concept"] = concepts.get(match["target_concept_id"])
            for step in match["steps"]:
                step["from_concept"] = concepts.get(step["from_concept_id"])
                step["to_concept"] = concepts.get(step["to_concept_id"])

        unique = {}
        for match in matches:
            key = (
                match["seed_concept_id"],
                match["target_concept_id"],
                tuple((s["relationship_id"], s["to_concept_id"]) for s in match["steps"]),
            )
            unique[key] = match
        return sorted(
            unique.values(),
            key=lambda item: (item["hop_count"], -item["path_weight"], item["target_concept_id"]),
        )
