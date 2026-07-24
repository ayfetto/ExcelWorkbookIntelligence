"""
understand_engine.py
----------------------------------------
Infrastructure Understand Engine (Phase 1)
Excel Anomaly Detector

This module defines the UnderstandEngine, which enriches a
WorkbookKnowledgeModel with structural workbook knowledge derived from
existing metadata and profile information.
"""

import re
from dataclasses import replace
from typing import Any, Dict

from workbook_intelligence.core.knowledge.workbook_knowledge_model import (
    WorkbookKnowledgeModel,
)


class UnderstandEngine:
    """Engine responsible for structural understanding of a workbook."""

    def __init__(self, workbook_knowledge_model: WorkbookKnowledgeModel) -> None:
        self.workbook_knowledge_model = workbook_knowledge_model

    def run(self) -> WorkbookKnowledgeModel:
        """Enriches the WorkbookKnowledgeModel with structural insights."""
        structural_insights = {
            "sheet_summaries": self._build_sheet_summaries(),
            "column_schemas": self._build_column_schemas(),
            "schema_consistency": self._build_schema_consistency(),
        }

        # Identifier discovery (Phase 2): statistical & structural heuristics
        identifier_insights = self._discover_identifiers()
        structural_insights["identifier_insights"] = identifier_insights

        # Schema mapping (Phase 3): discover column similarities across sheets
        schema_mappings = self._discover_schema_mappings()
        structural_insights["schema_mappings"] = schema_mappings

        # Relationship discovery (Phase 4): infer worksheet relationships from
        # schema mappings, identifiers, uniqueness and completeness signals.
        relationship_insights = self._discover_relationships(
            schema_mappings, identifier_insights
        )
        structural_insights["relationship_insights"] = relationship_insights

        # Entity discovery (Phase 5): infer entity candidates from structural
        # evidence, schema groups and relationships.
        entity_insights = self._discover_entities(
            schema_mappings, identifier_insights, relationship_insights
        )
        structural_insights["entity_insights"] = entity_insights

        return replace(
            self.workbook_knowledge_model,
            structural_insights=structural_insights,
        )

    def _build_sheet_summaries(self) -> Dict[str, Any]:
        return {
            sheet.sheet_name: {
                "row_count": sheet.row_count,
                "column_count": sheet.column_count,
                "column_names": sheet.column_names,
            }
            for sheet in self.workbook_knowledge_model.sheets
        }

    def _build_column_schemas(self) -> Dict[str, Dict[str, str]]:
        column_schemas: Dict[str, Dict[str, str]] = {}

        for sheet in self.workbook_knowledge_model.sheets:
            sheet_profile = self.workbook_knowledge_model.profile.get(sheet.sheet_name, {})
            columns_profile = sheet_profile.get("columns", {})
            column_schemas[sheet.sheet_name] = {
                column_name: columns_profile[column_name].get("dtype", "unknown")
                for column_name in sheet.column_names
                if column_name in columns_profile
            }

        return column_schemas

    def _build_schema_consistency(self) -> Dict[str, Any]:
        column_schemas = self._build_column_schemas()
        common_columns = self.workbook_knowledge_model.common_columns

        schema_by_column: Dict[str, Dict[str, list]] = {
            column: {} for column in common_columns
        }

        for sheet_name, columns in column_schemas.items():
            for column_name, dtype in columns.items():
                if column_name not in schema_by_column:
                    continue

                schema_by_column[column_name].setdefault(dtype, []).append(sheet_name)

        inconsistent_columns = {
            column_name: type_to_sheets
            for column_name, type_to_sheets in schema_by_column.items()
            if len(type_to_sheets) > 1
        }

        return {
            "common_columns": common_columns,
            "is_schema_consistent": len(inconsistent_columns) == 0,
            "inconsistent_columns": inconsistent_columns,
        }

    def _discover_identifiers(self) -> Dict[str, Any]:
        """
        Phase 2: Identifier Discovery using profiler statistics only.

        Detects identifier candidates using:
        - Uniqueness heuristics
        - Completeness analysis
        - Column name patterns
        - Data type characteristics

        Returns structure with primary keys, business identifiers, technical identifiers,
        unique columns, high cardinality columns, and identifier scores.
        """
        import re

        high_cardinality_threshold = 0.7

        result = {"sheets": {}}

        for sheet in self.workbook_knowledge_model.sheets:
            sheet_name = sheet.sheet_name
            total_rows = sheet.row_count
            sheet_profile = self.workbook_knowledge_model.profile.get(sheet_name, {})
            columns_profile = sheet_profile.get("columns", {})

            primary_key_candidates = []
            business_identifiers = []
            technical_identifiers = []
            unique_columns = []
            high_cardinality = []
            identifier_scores = {}

            for col_name in sheet.column_names:
                col_profile = columns_profile.get(col_name, {})

                # Extract statistics from profile
                null_count = col_profile.get("null_count", 0)
                empty_count = col_profile.get("empty_string_count", 0)
                distinct_count = col_profile.get("distinct_count", 0)
                dtype = col_profile.get("dtype", "unknown")

                # Calculate metrics
                valid_count = max(total_rows - null_count - empty_count, 0)
                uniqueness = self._calculate_uniqueness(distinct_count, valid_count)
                completeness = self._calculate_completeness(valid_count, total_rows)
                cardinality_ratio = (distinct_count / total_rows) if total_rows > 0 else 0.0

                # Pattern matching
                name_match_business = self._match_business_identifier(col_name)
                name_match_technical = self._match_technical_identifier(col_name)

                # Data type matching
                dtype_match_id = self._match_identifier_dtype(dtype)

                # Calculate weighted identifier score
                score, confidence = self._calculate_identifier_score(
                    uniqueness,
                    completeness,
                    name_match_business,
                    name_match_technical,
                    dtype_match_id,
                )

                # Classify identifiers
                if uniqueness >= 0.95 and completeness >= 0.98:
                    primary_key_candidates.append(col_name)
                elif uniqueness >= 0.90 and completeness >= 0.95:
                    unique_columns.append(col_name)

                if name_match_business:
                    business_identifiers.append(col_name)

                if name_match_technical:
                    technical_identifiers.append(col_name)

                if cardinality_ratio >= high_cardinality_threshold:
                    high_cardinality.append(col_name)

                # Store score and signals
                identifier_scores[col_name] = {
                    "score": score,
                    "confidence": confidence,
                    "signals": {
                        "uniqueness": uniqueness,
                        "completeness": completeness,
                        "name_match": name_match_business or name_match_technical,
                        "dtype_match": dtype_match_id,
                        "cardinality_ratio": cardinality_ratio,
                    },
                }

            result["sheets"][sheet_name] = {
                "primary_key_candidates": primary_key_candidates,
                "business_identifiers": business_identifiers,
                "technical_identifiers": technical_identifiers,
                "unique_columns": unique_columns,
                "high_cardinality": high_cardinality,
                "identifier_scores": identifier_scores,
            }

        return result

    def _calculate_uniqueness(self, distinct_count: int, valid_count: int) -> float:
        """Calculate uniqueness ratio between 0 and 1."""
        if valid_count == 0:
            return 0.0
        return min(1.0, distinct_count / valid_count)

    def _calculate_completeness(self, valid_count: int, total_rows: int) -> float:
        """Calculate completeness ratio between 0 and 1."""
        if total_rows == 0:
            return 0.0
        return min(1.0, valid_count / total_rows)

    def _match_business_identifier(self, col_name: str) -> bool:
        """Detect business identifier patterns in column name."""
        business_patterns = [
            r"customer", r"client", r"subscriber", r"account",
            r"wallet", r"contract", r"order", r"invoice",
            r"employee", r"member", r"passport", r"cin",
            r"msisdn", r"imsi", r"imei", r"external_code",
        ]

        col_lower = col_name.lower()
        return any(re.search(pattern, col_lower) for pattern in business_patterns)

    def _match_technical_identifier(self, col_name: str) -> bool:
        """Detect technical identifier patterns in column name."""
        technical_patterns = [
            r"uuid", r"guid", r"hash", r"token", r"key",
            r"reference", r"identifier", r"seq",
        ]

        col_lower = col_name.lower()
        return any(re.search(pattern, col_lower) for pattern in technical_patterns)

    def _match_identifier_dtype(self, dtype: str) -> bool:
        """Check if data type is suitable for identifiers."""
        dtype_lower = dtype.lower()
        identifier_dtypes = ["string", "utf", "int", "integer", "bigint", "uuid"]
        return any(itype in dtype_lower for itype in identifier_dtypes)

    def _calculate_identifier_score(
        self,
        uniqueness: float,
        completeness: float,
        name_match_business: bool,
        name_match_technical: bool,
        dtype_match: bool,
    ) -> tuple:
        """
        Calculate weighted identifier score and confidence.

        Weights:
        - Uniqueness: 40%
        - Completeness: 25%
        - Name Pattern: 20%
        - Data Type: 15%

        Returns (score, confidence) both between 0 and 1.
        """
        weights = {
            "uniqueness": 0.40,
            "completeness": 0.25,
            "name_pattern": 0.20,
            "dtype_match": 0.15,
        }

        name_pattern_score = 1.0 if (name_match_business or name_match_technical) else 0.0
        dtype_score = 1.0 if dtype_match else 0.0

        score = (
            weights["uniqueness"] * uniqueness
            + weights["completeness"] * completeness
            + weights["name_pattern"] * name_pattern_score
            + weights["dtype_match"] * dtype_score
        )

        # Confidence based on signal agreement
        signal_count = sum([uniqueness > 0.8, completeness > 0.9, name_match_business or name_match_technical, dtype_match])
        confidence = min(1.0, score + (0.1 * signal_count / 4))

        return round(score, 3), round(confidence, 3)

    def _discover_schema_mappings(self) -> dict:
        """Discover schema similarity mappings across sheets using only
        existing profile statistics and structural information.

        Signals used (no data re-scan):
        - normalized column name token overlap
        - dtype class match (string / numeric / temporal)
        - cardinality ratio similarity (distinct_count / total_rows)
        - completeness similarity (valid_count / total_rows)
        - uniqueness similarity (distinct_count / valid_count)
        - top values overlap (top_5_values from profiler)

        Output:
        - pairwise suggestions with scores
        - grouped mappings (connected components of similar columns)
        """
        from itertools import combinations
        import re

        # Build a flat list of columns with metrics
        cols = []  # items: (sheet_name, col_name, metrics)

        for sheet in self.workbook_knowledge_model.sheets:
            sheet_name = sheet.sheet_name
            total_rows = sheet.row_count
            sheet_profile = self.workbook_knowledge_model.profile.get(sheet_name, {})
            columns_profile = sheet_profile.get("columns", {})

            for col in sheet.column_names:
                col_profile = columns_profile.get(col, {})
                null_count = col_profile.get("null_count", 0)
                empty_count = col_profile.get("empty_string_count", 0)
                distinct_count = col_profile.get("distinct_count", 0)
                dtype = col_profile.get("dtype", "unknown")
                top_5 = [v.get("value") for v in col_profile.get("top_5_values", []) if isinstance(v, dict) and "value" in v]

                valid_count = max(total_rows - null_count - empty_count, 0)
                cardinality_ratio = (distinct_count / total_rows) if total_rows > 0 else 0.0
                completeness = (valid_count / total_rows) if total_rows > 0 else 0.0
                uniqueness = (distinct_count / valid_count) if valid_count > 0 else 0.0

                # Normalized tokens from column name
                norm = re.sub(r"[^a-z0-9]", " ", col.lower())
                tokens = [t for t in (tok.strip() for tok in norm.split()) if t]

                cols.append(
                    {
                        "sheet": sheet_name,
                        "col": col,
                        "dtype": dtype,
                        "top_5": top_5,
                        "cardinality_ratio": cardinality_ratio,
                        "completeness": completeness,
                        "uniqueness": uniqueness,
                        "tokens": tokens,
                    }
                )

        def dtype_class(dtype_str: str) -> str:
            s = dtype_str.lower()
            if "utf" in s or "str" in s or "string" in s:
                return "string"
            if "int" in s or "float" in s or "numeric" in s or "double" in s:
                return "numeric"
            if "date" in s or "time" in s:
                return "temporal"
            return "other"

        def tokens_similarity(a_tokens, b_tokens):
            if not a_tokens or not b_tokens:
                return 0.0
            set_a = set(a_tokens)
            set_b = set(b_tokens)
            inter = set_a.intersection(set_b)
            union = set_a.union(set_b)
            return len(inter) / len(union) if union else 0.0

        def top_values_overlap(a_top, b_top):
            if not a_top or not b_top:
                return 0.0
            sa = set(a_top)
            sb = set(b_top)
            inter = sa.intersection(sb)
            return len(inter) / min(len(sa), len(sb)) if min(len(sa), len(sb)) > 0 else 0.0

        # Pairwise compare columns from different sheets
        pair_suggestions = []  # list of (a, b, score, details)
        for a, b in combinations(cols, 2):
            if a["sheet"] == b["sheet"]:
                continue

            # signals
            name_sim = tokens_similarity(a["tokens"], b["tokens"])
            dtype_a = dtype_class(a["dtype"]) 
            dtype_b = dtype_class(b["dtype"]) 
            dtype_score = 1.0 if dtype_a == dtype_b else 0.0

            card_diff = abs(a["cardinality_ratio"] - b["cardinality_ratio"])
            card_score = max(0.0, 1.0 - card_diff)  # closer is better

            comp_diff = abs(a["completeness"] - b["completeness"])
            comp_score = max(0.0, 1.0 - comp_diff)

            uniq_diff = abs(a["uniqueness"] - b["uniqueness"])
            uniq_score = max(0.0, 1.0 - uniq_diff)

            top_overlap = top_values_overlap(a["top_5"], b["top_5"]) if a.get("top_5") and b.get("top_5") else 0.0

            # Weighted aggregation
            weights = {
                "name": 0.20,
                "dtype": 0.25,
                "cardinality": 0.15,
                "completeness": 0.15,
                "uniqueness": 0.15,
                "top_values": 0.10,
            }

            score = (
                weights["name"] * name_sim
                + weights["dtype"] * dtype_score
                + weights["cardinality"] * card_score
                + weights["completeness"] * comp_score
                + weights["uniqueness"] * uniq_score
                + weights["top_values"] * top_overlap
            )

            # Threshold for suggesting a mapping
            if score >= 0.65:
                details = {
                    "a": (a["sheet"], a["col"]),
                    "b": (b["sheet"], b["col"]),
                    "score": score,
                    "signals": {
                        "name_sim": name_sim,
                        "dtype_score": dtype_score,
                        "card_score": card_score,
                        "completeness_score": comp_score,
                        "uniqueness_score": uniq_score,
                        "top_values_overlap": top_overlap,
                    },
                }
                pair_suggestions.append(details)

        # Build graph of suggestions and extract connected components as groups
        graph = {}
        for p in pair_suggestions:
            a = tuple(p["a"])
            b = tuple(p["b"])
            graph.setdefault(a, set()).add(b)
            graph.setdefault(b, set()).add(a)

        visited = set()
        groups = []

        for node in graph.keys():
            if node in visited:
                continue
            # BFS
            stack = [node]
            comp = set()
            while stack:
                n = stack.pop()
                if n in visited:
                    continue
                visited.add(n)
                comp.add(n)
                for neigh in graph.get(n, []):
                    if neigh not in visited:
                        stack.append(neigh)
            groups.append(sorted(list(comp)))

        # For each group compute average pair score
        group_results = []
        for grp in groups:
            members = [tuple(m) for m in grp]
            # collect pairwise scores among members
            scores = []
            pairs = []
            for x, y in combinations(members, 2):
                # find pair suggestion
                found = next((p for p in pair_suggestions if (tuple(p["a"]) == x and tuple(p["b"]) == y) or (tuple(p["a"]) == y and tuple(p["b"]) == x)), None)
                if found:
                    scores.append(found["score"]) 
                    pairs.append({"a": found["a"], "b": found["b"], "score": found["score"]})
            avg_score = sum(scores) / len(scores) if scores else 0.0
            group_results.append({"members": members, "avg_score": avg_score, "pairs": pairs})

        return {"pair_suggestions": pair_suggestions, "groups": group_results}

    def _discover_relationships(
        self,
        schema_mappings: Dict[str, Any],
        identifier_insights: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Infer worksheet-level relationships from schema mapping and identifier evidence."""
        from collections import defaultdict

        relationships = []
        sheet_relations = defaultdict(list)

        primary_key_candidates = {
            (sheet, col)
            for sheet, sheet_insight in identifier_insights.get("sheets", {}).items()
            for col in sheet_insight.get("primary_key_candidates", [])
        }
        unique_columns = {
            (sheet, col)
            for sheet, sheet_insight in identifier_insights.get("sheets", {}).items()
            for col in sheet_insight.get("unique_columns", [])
        }
        high_card_columns = {
            (sheet, col)
            for sheet, sheet_insight in identifier_insights.get("sheets", {}).items()
            for col in sheet_insight.get("high_cardinality", [])
        }

        for suggestion in schema_mappings.get("pair_suggestions", []):
            a_sheet, a_col = suggestion["a"]
            b_sheet, b_col = suggestion["b"]
            score = suggestion["score"]
            signals = suggestion["signals"]

            if a_sheet == b_sheet:
                continue

            a_is_pk = (a_sheet, a_col) in primary_key_candidates
            b_is_pk = (b_sheet, b_col) in primary_key_candidates
            a_is_unique = (a_sheet, a_col) in unique_columns
            b_is_unique = (b_sheet, b_col) in unique_columns
            a_is_high_card = (a_sheet, a_col) in high_card_columns
            b_is_high_card = (b_sheet, b_col) in high_card_columns

            # determine directionality
            if a_is_pk and not b_is_pk:
                relationship_type = "One-to-Many"
                parent_sheet, child_sheet = a_sheet, b_sheet
                parent_column, child_column = a_col, b_col
            elif b_is_pk and not a_is_pk:
                relationship_type = "Many-to-One"
                parent_sheet, child_sheet = b_sheet, a_sheet
                parent_column, child_column = b_col, a_col
            elif a_is_pk and b_is_pk:
                relationship_type = "One-to-One"
                parent_sheet, child_sheet = a_sheet, b_sheet
                parent_column, child_column = a_col, b_col
            elif a_is_unique and not b_is_unique:
                relationship_type = "One-to-Many"
                parent_sheet, child_sheet = a_sheet, b_sheet
                parent_column, child_column = a_col, b_col
            elif b_is_unique and not a_is_unique:
                relationship_type = "Many-to-One"
                parent_sheet, child_sheet = b_sheet, a_sheet
                parent_column, child_column = b_col, a_col
            else:
                relationship_type = "One-to-One" if a_is_high_card and b_is_high_card else "Many-to-One"
                parent_sheet, child_sheet = a_sheet, b_sheet
                parent_column, child_column = a_col, b_col

            evidence = [
                f"schema mapping score={score:.2f}",
                f"dtype similarity={signals.get('dtype_score', 0.0):.2f}",
                f"name similarity={signals.get('name_sim', 0.0):.2f}",
                f"cardinality similarity={signals.get('card_score', 0.0):.2f}",
                f"completeness similarity={signals.get('completeness_score', 0.0):.2f}",
                f"uniqueness similarity={signals.get('uniqueness_score', 0.0):.2f}",
            ]
            if signals.get("top_values_overlap", 0.0) > 0:
                evidence.append(f"top values overlap={signals['top_values_overlap']:.2f}")
            if a_is_pk:
                evidence.append("a is primary key candidate")
            if b_is_pk:
                evidence.append("b is primary key candidate")
            if a_is_high_card:
                evidence.append("a is high-cardinality")
            if b_is_high_card:
                evidence.append("b is high-cardinality")

            confidence = min(1.0, score + 0.1 * (1 if a_is_pk or b_is_pk else 0))

            relationship = {
                "relationship_id": f"rel_{a_sheet}_{a_col}_to_{b_sheet}_{b_col}",
                "type": relationship_type,
                "score": confidence,
                "source": {"sheet": a_sheet, "column": a_col},
                "target": {"sheet": b_sheet, "column": b_col},
                "parent": {"sheet": parent_sheet, "column": parent_column},
                "child": {"sheet": child_sheet, "column": child_column},
                "possible_foreign_key": not (a_is_pk and b_is_pk),
                "evidence": evidence,
            }
            relationships.append(relationship)
            sheet_relations[(a_sheet, b_sheet)].append(relationship)
            sheet_relations[(b_sheet, a_sheet)].append(relationship)

        # summarize by sheet pair
        summary = []
        for (sheet_a, sheet_b), rels in sheet_relations.items():
            if sheet_a >= sheet_b:
                continue
            avg_score = sum(r["score"] for r in rels) / len(rels)
            summary.append(
                {
                    "sheet_a": sheet_a,
                    "sheet_b": sheet_b,
                    "relationship_count": len(rels),
                    "average_score": avg_score,
                    "relationship_types": sorted({r["type"] for r in rels}),
                }
            )

        return {
            "relationships": relationships,
            "sheet_pair_summary": summary,
        }

    def _discover_entities(
        self,
        schema_mappings: Dict[str, Any],
        identifier_insights: Dict[str, Any],
        relationship_insights: Dict[str, Any],
    ) -> Dict[str, Any]:
        """Infer entity candidates from schema groups, identifiers and relationships."""
        from collections import defaultdict
        import re

        # Build relationships by sheet
        sheet_relationships = defaultdict(list)
        for rel in relationship_insights.get("relationships", []):
            sheet_relationships[rel["source"]["sheet"]].append(rel)
            sheet_relationships[rel["target"]["sheet"]].append(rel)

        entities = []
        seen_sheets = set()

        def normalize_name(name: str) -> str:
            normalized = re.sub(r"[^a-z0-9]", "_", name.lower()).strip("_")
            return normalized or "entity"

        def entity_id_for_group(sheets, index):
            tokens = []
            for sheet in sheets:
                tokens.extend(re.findall(r"[a-z0-9]+", sheet.lower()))
            common = []
            if tokens:
                freq = {}
                for token in tokens:
                    freq[token] = freq.get(token, 0) + 1
                common = sorted(freq.items(), key=lambda item: (-item[1], item[0]))
            top_tokens = [token for token, _count in common[:3]]
            base = "_".join(top_tokens) if top_tokens else "group"
            return f"entity_{base}_{index}"

        # Create entity candidates for schema mapping groups first
        for idx, group in enumerate(schema_mappings.get("groups", []), start=1):
            members = [sheet for sheet, _col in group.get("members", [])]
            sheets = sorted(set(members))
            if not sheets:
                continue
            seen_sheets.update(sheets)

            related_identifiers = []
            scores = []
            evidence = [
                f"shared schema mapping group size={len(sheets)}",
                f"average group score={group.get('avg_score', 0.0):.2f}",
            ]
            # Collect identifiers from group sheets
            for sheet in sheets:
                for col in identifier_insights.get("sheets", {}).get(sheet, {}).get("primary_key_candidates", []):
                    related_identifiers.append({"sheet": sheet, "column": col, "role": "primary_key_candidate"})
                for col in identifier_insights.get("sheets", {}).get(sheet, {}).get("business_identifiers", []):
                    related_identifiers.append({"sheet": sheet, "column": col, "role": "business_identifier"})
                for col in identifier_insights.get("sheets", {}).get(sheet, {}).get("technical_identifiers", []):
                    related_identifiers.append({"sheet": sheet, "column": col, "role": "technical_identifier"})
                for rel in sheet_relationships.get(sheet, []):
                    if rel["score"] >= 0.5:
                        scores.append(rel["score"])
            confidence = max(0.0, min(1.0, group.get("avg_score", 0.0) * 0.8 + (sum(scores) / len(scores) if scores else 0.0) * 0.2))
            related_relationships = [rel["relationship_id"] for sheet in sheets for rel in sheet_relationships.get(sheet, [])]
            entities.append(
                {
                    "entity_id": entity_id_for_group(sheets, idx),
                    "source_worksheets": sheets,
                    "confidence": confidence,
                    "supporting_evidence": evidence,
                    "related_identifiers": related_identifiers,
                    "related_relationships": sorted(set(related_relationships)),
                }
            )

        # Create island entities for sheets not part of any mapping group
        for sheet in [sheet.sheet_name for sheet in self.workbook_knowledge_model.sheets]:
            if sheet in seen_sheets:
                continue
            sheet_insight = identifier_insights.get("sheets", {}).get(sheet, {})
            related_identifiers = []
            evidence = [f"isolated sheet {sheet}"]
            scores = []
            for col in sheet_insight.get("primary_key_candidates", []):
                related_identifiers.append({"sheet": sheet, "column": col, "role": "primary_key_candidate"})
                evidence.append(f"primary key candidate {col}")
            for col in sheet_insight.get("business_identifiers", []):
                related_identifiers.append({"sheet": sheet, "column": col, "role": "business_identifier"})
            for col in sheet_insight.get("technical_identifiers", []):
                related_identifiers.append({"sheet": sheet, "column": col, "role": "technical_identifier"})
            for rel in sheet_relationships.get(sheet, []):
                evidence.append(f"connected by relationship {rel['relationship_id']}")
                scores.append(rel["score"])
            confidence = max(0.0, min(1.0, 0.4 + (sum(scores) / len(scores) if scores else 0.0) * 0.6))
            related_relationships = [rel["relationship_id"] for rel in sheet_relationships.get(sheet, [])]
            entities.append(
                {
                    "entity_id": f"entity_{normalize_name(sheet)}",
                    "source_worksheets": [sheet],
                    "confidence": confidence,
                    "supporting_evidence": evidence,
                    "related_identifiers": related_identifiers,
                    "related_relationships": sorted(set(related_relationships)),
                }
            )

        return {"entities": entities}
