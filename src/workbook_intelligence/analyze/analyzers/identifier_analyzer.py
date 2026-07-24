"""
identifier_analyzer.py
----------------------------------------
Uses identifier knowledge to enrich Findings.
Excel Anomaly Detector
"""

from collections import defaultdict
from typing import Dict, List, Optional

from .base_analyzer import BaseAnalyzer
from workbook_intelligence.analyze.analysis_context import AnalysisContext
from workbook_intelligence.analyze.finding_builder import FindingBuilder

from workbook_intelligence.core.findings import (
    Finding,
    FindingCategory,
    FindingSeverity,
    FindingSource,
)
from workbook_intelligence.core.knowledge.workbook_knowledge_model import (
    WorkbookKnowledgeModel,
)
from workbook_intelligence.core.utils.rule_result import RuleResult


class IdentifierAnalyzer(BaseAnalyzer):
    def __init__(self, finding_builder: FindingBuilder) -> None:
        super().__init__(finding_builder)

    def _run(self, context: AnalysisContext) -> List[Finding]:
        workbook_knowledge_model = context.workbook_knowledge_model
        identifier_insights = workbook_knowledge_model.structural_insights.get(
            "identifier_insights", {}
        )
        if not isinstance(identifier_insights, dict):
            return []

        sheet_insights = identifier_insights.get("sheets", {})
        if not sheet_insights:
            return []

        findings: List[Finding] = []
        findings.extend(
            self._build_sheet_identifier_findings(
                sheet_insights, workbook_knowledge_model.file_name
            )
        )
        findings.extend(
            self._build_shared_identifier_findings(sheet_insights, workbook_knowledge_model.file_name)
        )

        return findings

    def _build_sheet_identifier_findings(
        self, sheet_insights: Dict[str, Dict[str, List[str]]], workbook_name: Optional[str]
    ) -> List[Finding]:
        findings: List[Finding] = []

        for sheet_name, sheet_insight in sheet_insights.items():
            primary_keys = sheet_insight.get("primary_key_candidates", [])
            business_ids = sheet_insight.get("business_identifiers", [])
            technical_ids = sheet_insight.get("technical_identifiers", [])
            composite_ids = sheet_insight.get("composite_identifiers", [])
            unique_columns = sheet_insight.get("unique_columns", [])
            low_confidence = sheet_insight.get("low_confidence_identifiers", [])

            has_identifier = bool(
                primary_keys or business_ids or technical_ids or composite_ids
            )
            if not has_identifier:
                continue

            evidence = []
            if primary_keys:
                evidence.append(
                    f"primary key candidates: {', '.join(primary_keys)}"
                )
            if business_ids:
                evidence.append(
                    f"business identifier candidates: {', '.join(business_ids)}"
                )
            if technical_ids:
                evidence.append(
                    f"technical identifier candidates: {', '.join(technical_ids)}"
                )
            if composite_ids:
                evidence.append(
                    f"composite identifier candidates: {', '.join(composite_ids)}"
                )
            if unique_columns:
                evidence.append(
                    f"unique identifier-like columns: {', '.join(unique_columns)}"
                )
            if low_confidence:
                evidence.append(
                    f"low confidence identifier candidates: {', '.join(low_confidence)}"
                )

            severity = self._resolve_severity(
                primary_keys, business_ids, technical_ids, composite_ids, low_confidence
            )
            confidence = self._resolve_confidence(
                primary_keys,
                business_ids,
                technical_ids,
                composite_ids,
                low_confidence,
            )

            title = f"Identifier candidates detected in worksheet '{sheet_name}'"
            summary_parts = []
            if primary_keys:
                summary_parts.append(
                    f"Detected {len(primary_keys)} primary key candidate(s)."
                )
            if business_ids:
                summary_parts.append(
                    f"Detected {len(business_ids)} business identifier candidate(s)."
                )
            if technical_ids:
                summary_parts.append(
                    f"Detected {len(technical_ids)} technical identifier candidate(s)."
                )
            if composite_ids:
                summary_parts.append(
                    f"Detected {len(composite_ids)} composite identifier candidate(s)."
                )
            if low_confidence:
                summary_parts.append(
                    "Some identifier candidates have low confidence."
                )

            summary = " ".join(summary_parts)
            if not summary:
                summary = "Identifier candidates were detected based on workbook structural knowledge."

            findings.append(
                self.finding_builder.build(
                    title=title,
                    summary=summary,
                    category=FindingCategory.IDENTIFIER,
                    severity=severity,
                    source=FindingSource.OTHER,
                    confidence=confidence,
                    business_impact=self._resolve_business_impact(severity),
                    affected_workbook=workbook_name,
                    affected_sheets=[sheet_name],
                    affected_columns=(
                        primary_keys
                        + business_ids
                        + technical_ids
                        + composite_ids
                        + unique_columns
                    ),
                    evidence=[
                        self.finding_builder.build_evidence(
                            description="Identifier analysis evidence.",
                            detail="; ".join(evidence) if evidence else None,
                            confidence=confidence,
                            metadata={
                                "sheet": sheet_name,
                                "primary_key_candidates": primary_keys,
                                "business_identifiers": business_ids,
                                "technical_identifiers": technical_ids,
                                "composite_identifiers": composite_ids,
                                "unique_columns": unique_columns,
                                "low_confidence_identifiers": low_confidence,
                            },
                        )
                    ],
                    recommendations=[
                        self.finding_builder.build_recommendation(
                            summary=self._resolve_recommendation(
                                primary_keys,
                                business_ids,
                                technical_ids,
                                composite_ids,
                                low_confidence,
                            ),
                            action=self._resolve_action(
                                primary_keys,
                                business_ids,
                                technical_ids,
                                composite_ids,
                                low_confidence,
                            ),
                            priority=self._resolve_business_impact(severity),
                        )
                    ],
                    metadata={
                        "sheet": sheet_name,
                        "identifier_roles": {
                            "primary_key_candidates": primary_keys,
                            "business_identifiers": business_ids,
                            "technical_identifiers": technical_ids,
                            "composite_identifiers": composite_ids,
                            "unique_columns": unique_columns,
                            "low_confidence_identifiers": low_confidence,
                        }
                    },
                )
            )

        return findings

    def _build_shared_identifier_findings(
        self,
        sheet_insights: Dict[str, Dict[str, List[str]]],
        workbook_name: Optional[str],
    ) -> List[Finding]:
        shared: Dict[str, Dict[str, List[str]]] = defaultdict(lambda: defaultdict(list))

        for sheet_name, sheet_insight in sheet_insights.items():
            for role in [
                "primary_key_candidates",
                "business_identifiers",
                "technical_identifiers",
                "composite_identifiers",
            ]:
                for column_name in sheet_insight.get(role, []):
                    shared[column_name][role].append(sheet_name)

        findings: List[Finding] = []
        for column_name, roles in shared.items():
            all_sheets = sorted({sheet for sheets in roles.values() for sheet in sheets})
            if len(all_sheets) < 2:
                continue

            evidence = [
                f"Column '{column_name}' is used as {role} in sheets: {', '.join(sheets)}"
                for role, sheets in roles.items()
                if sheets
            ]
            severity = FindingSeverity.MEDIUM
            confidence = self._shared_identifier_confidence(roles)
            title = (
                f"Shared identifier candidate '{column_name}' found across {len(all_sheets)} worksheets"
            )
            summary = (
                f"Worksheet columns named '{column_name}' appear as identifier candidates in {len(all_sheets)} sheets."
            )

            findings.append(
                self.finding_builder.build(
                    title=title,
                    summary=summary,
                    category=FindingCategory.IDENTIFIER,
                    severity=severity,
                    source=FindingSource.OTHER,
                    confidence=confidence,
                    business_impact=self._resolve_business_impact(severity),
                    affected_workbook=workbook_name,
                    affected_sheets=all_sheets,
                    affected_columns=[column_name],
                    evidence=[
                        self.finding_builder.build_evidence(
                            description="Shared identifier evidence.",
                            detail="; ".join(evidence) if evidence else None,
                            confidence=confidence,
                            metadata={
                                "column": column_name,
                                "roles": {
                                    role: sheets for role, sheets in roles.items()
                                },
                            },
                        )
                    ],
                    recommendations=[
                        self.finding_builder.build_recommendation(
                            summary=(
                                "Review shared identifier candidates across worksheets and "
                                "confirm whether they represent the same business concept."
                            ),
                            action=(
                                "Validate the shared column across worksheets and consolidate "
                                "identifier definitions where appropriate."
                            ),
                            priority=self._resolve_business_impact(severity),
                        )
                    ],
                    metadata={
                        "column": column_name,
                        "roles": {
                            role: sheets for role, sheets in roles.items()
                        },
                    },
                )
            )

        return findings

    def _resolve_severity(
        self,
        primary_keys: List[str],
        business_ids: List[str],
        technical_ids: List[str],
        composite_ids: List[str],
        low_confidence: List[str],
    ) -> FindingSeverity:
        if low_confidence:
            return FindingSeverity.HIGH
        if primary_keys or business_ids:
            return FindingSeverity.MEDIUM
        if composite_ids:
            return FindingSeverity.LOW
        if technical_ids:
            return FindingSeverity.LOW
        return FindingSeverity.INFO

    def _resolve_confidence(
        self,
        primary_keys: List[str],
        business_ids: List[str],
        technical_ids: List[str],
        composite_ids: List[str],
        low_confidence: List[str],
    ) -> float:
        confidence = 0.0
        if primary_keys:
            confidence += 0.5
        if business_ids:
            confidence += 0.3
        if technical_ids:
            confidence += 0.1
        if composite_ids:
            confidence += 0.1
        if low_confidence:
            confidence = max(0.1, confidence - 0.2)
        return min(1.0, confidence)

    def _shared_identifier_confidence(
        self, roles: Dict[str, List[str]]
    ) -> float:
        score = 0.0
        if roles.get("primary_key_candidates"):
            score += 0.4
        if roles.get("business_identifiers"):
            score += 0.3
        if roles.get("technical_identifiers"):
            score += 0.2
        if roles.get("composite_identifiers"):
            score += 0.1
        sheet_count = len({sheet for sheets in roles.values() for sheet in sheets})
        score += min(sheet_count - 1, 2) * 0.1
        return min(1.0, score)

    def _resolve_business_impact(self, severity: FindingSeverity) -> str:
        if severity in (FindingSeverity.CRITICAL, FindingSeverity.HIGH):
            return "High"
        if severity == FindingSeverity.MEDIUM:
            return "Medium"
        if severity == FindingSeverity.LOW:
            return "Low"
        return "Informational"

    def _resolve_recommendation(
        self,
        primary_keys: List[str],
        business_ids: List[str],
        technical_ids: List[str],
        composite_ids: List[str],
        low_confidence: List[str],
    ) -> str:
        if low_confidence:
            return (
                "Review low confidence identifier candidates and strengthen the "
                "identifier model before using them in business analysis."
            )
        if primary_keys or business_ids:
            return (
                "Review the identified business and primary key candidates and "
                "confirm they are stable identifiers for the workbook."
            )
        if composite_ids:
            return (
                "Review composite identifier candidates and verify whether they "
                "should be treated as a single business key."
            )
        return (
            "Review technical identifier candidates and determine whether a "
            "business identifier should be defined instead."
        )

    def _resolve_action(
        self,
        primary_keys: List[str],
        business_ids: List[str],
        technical_ids: List[str],
        composite_ids: List[str],
        low_confidence: List[str],
    ) -> Optional[str]:
        if low_confidence:
            return (
                "Reevaluate the confidence of identifier candidates and prioritize "
                "higher-confidence keys."
            )
        if primary_keys or business_ids:
            return (
                "Validate primary and business identifiers for stability and "
                "cross-sheet consistency."
            )
        if composite_ids:
            return (
                "Verify whether composite identifiers represent a meaningful joint key."
            )
        return (
            "Clarify the role of technical identifiers and identify any missing "
            "business keys."
        )
