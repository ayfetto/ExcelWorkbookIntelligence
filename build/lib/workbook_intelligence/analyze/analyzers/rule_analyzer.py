"""
rule_analyzer.py
----------------------------------------
Transforms RuleResults into Findings.
Excel Anomaly Detector
"""

import re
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


class RuleAnalyzer(BaseAnalyzer):
    def __init__(self, finding_builder: FindingBuilder) -> None:
        super().__init__(finding_builder)

    def _run(self, context: AnalysisContext) -> List[Finding]:
        findings: List[Finding] = []

        for rule_result in context.rule_results:
            if not rule_result.has_anomalies:
                continue

            finding = self._build_finding(context.workbook_knowledge_model, rule_result)
            if finding is not None:
                findings.append(finding)

        return findings

    def _build_finding(
        self,
        workbook_knowledge_model: WorkbookKnowledgeModel,
        rule_result: RuleResult,
    ) -> Optional[Finding]:
        category = self._resolve_category(rule_result)
        severity = self._resolve_severity(rule_result)
        impact = self._resolve_business_impact(severity)
        workbook_name = workbook_knowledge_model.file_name
        affected_columns = self._extract_affected_columns(rule_result)
        evidence = [
            self.finding_builder.build_evidence(
                description=f"Rule '{rule_result.rule_name}' execution evidence.",
                detail=self._build_evidence_detail(rule_result),
                confidence=0.0,
                metadata=self._build_evidence_metadata(rule_result),
            )
        ]
        recommendations = [
            self.finding_builder.build_recommendation(
                summary=self._resolve_recommendation(rule_result, category),
                action=self._resolve_recommendation_action(category),
                priority=impact,
            )
        ]

        return self.finding_builder.build(
            title=self._build_title(rule_result),
            summary=rule_result.description or self._build_title(rule_result),
            category=category,
            severity=severity,
            source=FindingSource.RULE_ENGINE,
            confidence=rule_result.metadata.get("confidence", 0.0),
            business_impact=impact,
            affected_workbook=workbook_name,
            affected_sheets=[rule_result.source_sheet] if rule_result.source_sheet else [],
            affected_columns=affected_columns,
            affected_rows=rule_result.rows_count,
            evidence=evidence,
            recommendations=recommendations,
            metadata=self._build_metadata(rule_result),
        )

    def _build_title(self, rule_result: RuleResult) -> str:
        rows = rule_result.rows_count
        return f"Rule '{rule_result.rule_name}' detected {rows} issue{'s' if rows != 1 else ''}."

    def _resolve_category(self, rule_result: RuleResult) -> FindingCategory:
        rule_name = rule_result.rule_name.lower()
        description = rule_result.description.lower()
        tokens = set(re.split(r"[\W_]+", rule_name))
        if "identifier" in tokens or "id" in tokens or "key" in tokens:
            return FindingCategory.IDENTIFIER

        quality_keywords = [
            "duplicate",
            "missing",
            "invalid",
            "null",
            "empty",
            "format",
            "uniqueness",
            "integrity",
            "consistency",
            "quality",
            "error",
            "violation",
        ]
        if any(keyword in rule_name or keyword in description for keyword in quality_keywords):
            return FindingCategory.QUALITY

        return FindingCategory.OTHER

    def _resolve_severity(self, rule_result: RuleResult) -> FindingSeverity:
        try:
            return FindingSeverity[rule_result.severity.name]
        except KeyError:
            return FindingSeverity.INFO

    def _resolve_business_impact(self, severity: FindingSeverity) -> str:
        if severity in (FindingSeverity.CRITICAL, FindingSeverity.HIGH):
            return "High"
        if severity == FindingSeverity.MEDIUM:
            return "Medium"
        if severity == FindingSeverity.LOW:
            return "Low"
        return "Informational"

    def _resolve_recommendation(self, rule_result: RuleResult, category: FindingCategory) -> str:
        if category == FindingCategory.IDENTIFIER:
            return "Review identifier rules and validate reference keys across worksheets."
        if category == FindingCategory.QUALITY:
            return "Review the reported data quality issues and apply the appropriate corrections."
        return "Review the rule findings and address the reported workbook issues."

    def _resolve_recommendation_action(
        self, category: FindingCategory
    ) -> Optional[str]:
        if category == FindingCategory.IDENTIFIER:
            return "Validate identifier definitions and consistency across sheets."
        if category == FindingCategory.QUALITY:
            return "Investigate the affected records and correct quality errors."
        return "Review the rule execution results."

    def _extract_affected_columns(self, rule_result: RuleResult) -> List[str]:
        try:
            return list(rule_result.dataframe.columns)
        except Exception:
            return []

    def _build_evidence_detail(self, rule_result: RuleResult) -> str:
        return (
            f"Rule: {rule_result.rule_name}; "
            f"Sheet: {rule_result.source_sheet}; "
            f"Rows: {rule_result.rows_count}; "
            f"Duration: {rule_result.duration_ms} ms; "
            f"Version: {rule_result.rule_version}."
        )

    def _build_evidence_metadata(self, rule_result: RuleResult) -> Dict[str, object]:
        metadata = {
            "rule_name": rule_result.rule_name,
            "rule_version": rule_result.rule_version,
            "severity": rule_result.severity.value,
            "source_sheet": rule_result.source_sheet,
            "rows_count": rule_result.rows_count,
            "duration_ms": rule_result.duration_ms,
            "include_in_report": rule_result.include_in_report,
        }
        metadata.update(rule_result.metadata or {})
        return metadata

    def _build_metadata(self, rule_result: RuleResult) -> Dict[str, object]:
        return {
            "rule_name": rule_result.rule_name,
            "rule_version": rule_result.rule_version,
            "result_id": str(rule_result.result_id),
            "execution_datetime": rule_result.execution_datetime.isoformat(),
            "include_in_report": rule_result.include_in_report,
            **(rule_result.metadata or {}),
        }
