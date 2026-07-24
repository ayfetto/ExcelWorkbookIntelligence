"""
relationship_analyzer.py
----------------------------------------
Uses relationship knowledge to generate Findings.
Excel Anomaly Detector
"""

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


class RelationshipAnalyzer(BaseAnalyzer):
    def __init__(self, finding_builder: FindingBuilder) -> None:
        super().__init__(finding_builder)

    def _run(self, context: AnalysisContext) -> List[Finding]:
        workbook_knowledge_model = context.workbook_knowledge_model
        relationship_insights = workbook_knowledge_model.structural_insights.get(
            "relationship_insights", {}
        )
        if not isinstance(relationship_insights, dict):
            return []

        relationships = relationship_insights.get("relationships", [])
        if not relationships:
            return []

        findings: List[Finding] = []
        for relationship in relationships:
            finding = self._build_relationship_finding(
                relationship, workbook_knowledge_model.file_name
            )
            if finding is not None:
                findings.append(finding)

        return findings

    def _build_relationship_finding(
        self,
        relationship: Dict[str, object],
        workbook_name: Optional[str],
    ) -> Optional[Finding]:
        score = float(relationship.get("score", 0.0))
        relationship_type = relationship.get("type", "Unknown")
        possible_fk = bool(relationship.get("possible_foreign_key", False))
        parent = relationship.get("parent", {})
        child = relationship.get("child", {})
        source_sheet = relationship.get("source", {}).get("sheet")
        target_sheet = relationship.get("target", {}).get("sheet")

        if score < 0.4:
            return None

        title = self._build_title(relationship_type, source_sheet, target_sheet)
        summary = self._build_summary(
            relationship_type, score, possible_fk, parent, child
        )
        severity = self._resolve_severity(score, possible_fk)
        confidence = self._resolve_confidence(score, possible_fk)
        evidence_lines = self._build_evidence_lines(relationship, parent, child)
        metadata = {
            "relationship_id": relationship.get("relationship_id"),
            "type": relationship_type,
            "score": score,
            "possible_foreign_key": possible_fk,
            "parent": parent,
            "child": child,
            "source": relationship.get("source"),
            "target": relationship.get("target"),
        }

        return self.finding_builder.build(
            title=title,
            summary=summary,
            category=FindingCategory.RELATIONSHIP,
            severity=severity,
            source=FindingSource.RELATIONSHIP_ENGINE,
            confidence=confidence,
            business_impact=self._resolve_business_impact(severity),
            affected_workbook=workbook_name,
            affected_sheets=list({source_sheet, target_sheet} - {None}),
            affected_columns=[
                col for col in [parent.get("column"), child.get("column")] if col
            ],
            evidence=[
                self.finding_builder.build_evidence(
                    description="Relationship intelligence evidence.",
                    detail="; ".join(evidence_lines) if evidence_lines else None,
                    confidence=confidence,
                    metadata=metadata,
                )
            ],
            recommendations=[
                self.finding_builder.build_recommendation(
                    summary=self._resolve_recommendation(
                        relationship_type, score, possible_fk
                    ),
                    action=self._resolve_action(
                        relationship_type, score, possible_fk
                    ),
                    priority=self._resolve_business_impact(severity),
                    metadata={
                        "relationship_id": relationship.get("relationship_id")
                    },
                )
            ],
            metadata=metadata,
        )

    def _build_title(
        self,
        relationship_type: str,
        source_sheet: Optional[str],
        target_sheet: Optional[str],
    ) -> str:
        if relationship_type in ("One-to-Many", "Many-to-One"):
            return (
                f"Identified {relationship_type} relationship between "
                f"'{source_sheet}' and '{target_sheet}'."
            )
        return (
            f"Identified {relationship_type} relationship candidate "
            f"between '{source_sheet}' and '{target_sheet}'."
        )

    def _build_summary(
        self,
        relationship_type: str,
        score: float,
        possible_fk: bool,
        parent: Dict[str, object],
        child: Dict[str, object],
    ) -> str:
        summary_parts = [
            f"Detected a {relationship_type} relationship with confidence {score:.2f}."
        ]
        if possible_fk:
            summary_parts.append(
                "The relationship is a strong foreign key candidate.")
        if parent and child:
            summary_parts.append(
                f"Parent worksheet: {parent.get('sheet')} (column: {parent.get('column')})."
            )
            summary_parts.append(
                f"Child worksheet: {child.get('sheet')} (column: {child.get('column')})."
            )
        return " ".join(summary_parts)

    def _build_evidence_lines(
        self,
        relationship: Dict[str, object],
        parent: Dict[str, object],
        child: Dict[str, object],
    ) -> List[str]:
        evidence = []
        evidence.append(f"Relationship type: {relationship.get('type')}")
        evidence.append(f"Score: {relationship.get('score', 0.0):.2f}")
        evidence.append(
            f"Possible foreign key: {'yes' if relationship.get('possible_foreign_key') else 'no'}"
        )
        if parent:
            evidence.append(
                f"Parent sheet: {parent.get('sheet')} column: {parent.get('column')}"
            )
        if child:
            evidence.append(
                f"Child sheet: {child.get('sheet')} column: {child.get('column')}"
            )
        if relationship.get("evidence"):
            evidence.extend(
                [
                    f"Evidence: {line}"
                    for line in relationship.get("evidence", [])
                    if isinstance(line, str)
                ]
            )
        return evidence

    def _resolve_severity(
        self,
        score: float,
        possible_fk: bool,
    ) -> FindingSeverity:
        if score >= 0.85 and possible_fk:
            return FindingSeverity.HIGH
        if score >= 0.65:
            return FindingSeverity.MEDIUM
        return FindingSeverity.LOW

    def _resolve_confidence(
        self,
        score: float,
        possible_fk: bool,
    ) -> float:
        confidence = score
        if possible_fk:
            confidence = min(1.0, confidence + 0.05)
        return confidence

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
        relationship_type: str,
        score: float,
        possible_fk: bool,
    ) -> str:
        if possible_fk and score >= 0.85:
            return (
                "This relationship is a strong foreign key candidate; validate "
                "referential integrity before migration or consolidation."
            )
        if score >= 0.65:
            return (
                "Review this relationship as a likely worksheet linkage and "
                "confirm its business semantics."
            )
        return (
            "This relationship appears weak and should be validated before "
            "using it for migration planning."
        )

    def _resolve_action(
        self,
        relationship_type: str,
        score: float,
        possible_fk: bool,
    ) -> Optional[str]:
        if possible_fk and score >= 0.85:
            return (
                "Validate referential integrity and use as a migration anchor if consistent."
            )
        if score >= 0.65:
            return (
                "Confirm the relationship direction and business meaning across worksheets."
            )
        return (
            "Verify the relationship evidence and decide whether it can safely guide workbook consolidation."
        )
