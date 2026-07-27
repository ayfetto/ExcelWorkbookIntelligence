"""
data_integrity_analyzer.py
----------------------------------------
Evaluates workbook data integrity using existing quality and consistency knowledge.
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


class DataIntegrityAnalyzer(BaseAnalyzer):
    def __init__(self, finding_builder: FindingBuilder) -> None:
        super().__init__(finding_builder)

    def _run(self, context: AnalysisContext) -> List[Finding]:
        workbook_knowledge_model = context.workbook_knowledge_model
        rule_results = context.rule_results
        quality_findings = self._analyze_quality(
            workbook_knowledge_model, rule_results
        )
        consistency_findings = self._analyze_consistency(
            workbook_knowledge_model, rule_results
        )
        return quality_findings + consistency_findings

    def _analyze_quality(
        self,
        workbook_knowledge_model: WorkbookKnowledgeModel,
        rule_results: List[RuleResult],
    ) -> List[Finding]:
        findings: List[Finding] = []
        sheet_summary = self._summarize_rule_results(rule_results)
        identifier_insights = workbook_knowledge_model.structural_insights.get(
            "identifier_insights", {}
        )

        findings.extend(
            self._build_sheet_quality_findings(
                sheet_summary,
                identifier_insights,
                workbook_knowledge_model.file_name,
            )
        )
        findings.extend(
            self._build_identifier_quality_findings(
                workbook_knowledge_model, identifier_insights
            )
        )

        return findings

    def _analyze_consistency(
        self,
        workbook_knowledge_model: WorkbookKnowledgeModel,
        rule_results: List[RuleResult],
    ) -> List[Finding]:
        findings: List[Finding] = []
        relationship_insights = workbook_knowledge_model.structural_insights.get(
            "relationship_insights", {}
        )
        if not isinstance(relationship_insights, dict):
            return findings

        relationships = relationship_insights.get("relationships", [])
        if not relationships:
            return findings

        sheet_summary = self._summarize_rule_results(rule_results)
        for relationship in relationships:
            score = float(relationship.get("score", 0.0))
            if score < 0.4:
                continue

            parent = relationship.get("parent", {})
            child = relationship.get("child", {})
            parent_sheet = parent.get("sheet")
            child_sheet = child.get("sheet")
            sheet_issues = self._relationship_sheet_issues(
                sheet_summary, parent_sheet, child_sheet
            )

            if score >= 0.65 or self._has_sheet_issues(sheet_issues):
                finding = self._build_relationship_integrity_finding(
                    relationship,
                    workbook_knowledge_model.file_name,
                    sheet_issues,
                )
                if finding is not None:
                    findings.append(finding)

        return [f for f in findings if f is not None]

    def _summarize_rule_results(
        self, rule_results: List[RuleResult]
    ) -> Dict[str, Dict[str, List[RuleResult]]]:
        summary: Dict[str, Dict[str, List[RuleResult]]] = defaultdict(
            lambda: {
                "missing": [],
                "duplicate": [],
                "invalid": [],
                "other": [],
            }
        )
        for rule_result in rule_results:
            if not rule_result.has_anomalies:
                continue

            sheet = rule_result.source_sheet or "unknown"
            name = rule_result.rule_name.lower()
            description = rule_result.description.lower()
            if "missing" in name or "missing" in description:
                summary[sheet]["missing"].append(rule_result)
            elif "duplicate" in name or "duplicate" in description:
                summary[sheet]["duplicate"].append(rule_result)
            elif "invalid" in name or "invalid" in description:
                summary[sheet]["invalid"].append(rule_result)
            else:
                summary[sheet]["other"].append(rule_result)

        return summary

    def _build_sheet_quality_findings(
        self,
        sheet_summary: Dict[str, Dict[str, List[RuleResult]]],
        identifier_insights: Dict[str, object],
        workbook_name: Optional[str],
    ) -> List[Finding]:
        findings: List[Finding] = []
        for sheet_name, groups in sheet_summary.items():
            if not any(groups.values()):
                continue

            dup_rules = groups["duplicate"]
            missing_rules = groups["missing"]
            invalid_rules = groups["invalid"]

            if not (dup_rules or missing_rules or invalid_rules):
                continue

            title = f"Data integrity issues detected in worksheet '{sheet_name}'"
            severity = FindingSeverity.MEDIUM
            if dup_rules:
                severity = FindingSeverity.HIGH
            elif invalid_rules:
                severity = FindingSeverity.MEDIUM
            elif missing_rules:
                severity = FindingSeverity.MEDIUM

            matching_identifier = identifier_insights.get("sheets", {}).get(sheet_name, {})
            if dup_rules and matching_identifier.get("primary_key_candidates"):
                severity = FindingSeverity.HIGH

            rule_names = sorted({rr.rule_name for group in groups.values() for rr in group})
            evidence_text = []
            if missing_rules:
                evidence_text.append(
                    f"Missing value rules: {', '.join(sorted({r.rule_name for r in missing_rules}))}"
                )
            if dup_rules:
                evidence_text.append(
                    f"Duplicate rules: {', '.join(sorted({r.rule_name for r in dup_rules}))}"
                )
            if invalid_rules:
                evidence_text.append(
                    f"Invalid value rules: {', '.join(sorted({r.rule_name for r in invalid_rules}))}"
                )

            evidence_lines = [
                f"{len(missing_rules)} missing value finding(s)",
                f"{len(dup_rules)} duplicate finding(s)",
                f"{len(invalid_rules)} invalid data finding(s)",
            ]
            evidence_lines.extend(evidence_text)

            findings.append(
                self.finding_builder.build(
                    title=title,
                    summary=(
                        "Workbook data integrity issues were detected in this worksheet. "
                        "Review the affected rules and prioritize remediation."
                    ),
                    category=FindingCategory.QUALITY,
                    severity=severity,
                    source=FindingSource.QUALITY_ENGINE,
                    confidence=min(1.0, 0.6 + len(dup_rules) * 0.1),
                    business_impact=self._resolve_business_impact(severity),
                    affected_workbook=workbook_name,
                    affected_sheets=[sheet_name],
                    affected_columns=self._collect_columns_from_rules(groups),
                    evidence=[
                        self.finding_builder.build_evidence(
                            description="Data integrity rule evidence.",
                            detail="; ".join(evidence_lines),
                            confidence=min(1.0, 0.6 + len(dup_rules) * 0.1),
                            metadata={
                                "sheet": sheet_name,
                                "rule_names": rule_names,
                                "duplicate_rules": [r.rule_name for r in dup_rules],
                                "missing_rules": [r.rule_name for r in missing_rules],
                                "invalid_rules": [r.rule_name for r in invalid_rules],
                            },
                        )
                    ],
                    recommendations=[
                        self.finding_builder.build_recommendation(
                            summary=(
                                "Review the quality issues in this worksheet and "
                                "address missing, duplicate or invalid values before "
                                "using the data for reporting or migration."
                            ),
                            action=(
                                "Inspect the affected rows and apply fixes to the data model "
                                "or record-level values as appropriate."
                            ),
                            priority=self._resolve_business_impact(severity),
                        )
                    ],
                    metadata={
                        "sheet": sheet_name,
                        "rule_counts": {
                            "missing": len(missing_rules),
                            "duplicate": len(dup_rules),
                            "invalid": len(invalid_rules),
                        },
                    },
                )
            )

        return findings

    def _build_identifier_quality_findings(
        self,
        workbook_knowledge_model: WorkbookKnowledgeModel,
        identifier_insights: Dict[str, object],
    ) -> List[Finding]:
        findings: List[Finding] = []
        profile = workbook_knowledge_model.profile
        for sheet_name, sheet_insight in identifier_insights.get("sheets", {}).items():
            for role in [
                "primary_key_candidates",
                "business_identifiers",
                "technical_identifiers",
                "composite_identifiers",
            ]:
                for column_name in sheet_insight.get(role, []):
                    col_profile = profile.get(sheet_name, {}).get("columns", {}).get(
                        column_name, {}
                    )
                    if not col_profile:
                        continue

                    total_rows = col_profile.get("row_count", 0)
                    null_count = col_profile.get("null_count", 0)
                    empty_count = col_profile.get("empty_string_count", 0)
                    distinct_count = col_profile.get("distinct_count", 0)
                    valid_count = max(total_rows - null_count - empty_count, 0)
                    completeness = (
                        valid_count / total_rows if total_rows > 0 else 0.0
                    )
                    uniqueness = (
                        distinct_count / valid_count if valid_count > 0 else 0.0
                    )
                    low_completeness = completeness < 0.85
                    low_uniqueness = uniqueness < 0.9
                    if not (low_completeness or low_uniqueness):
                        continue

                    severity = FindingSeverity.MEDIUM
                    if low_completeness and low_uniqueness:
                        severity = FindingSeverity.HIGH

                    evidence_lines = [
                        f"Identifier role: {role}",
                        f"Completeness: {completeness:.2f}",
                        f"Uniqueness: {uniqueness:.2f}",
                    ]
                    if role == "primary_key_candidates":
                        evidence_lines.append(
                            "Primary key candidates are expected to be highly complete and unique."
                        )

                    findings.append(
                        self.finding_builder.build(
                            title=(
                                f"Identifier quality risk detected for column '{column_name}' "
                                f"in worksheet '{sheet_name}'"
                            ),
                            summary=(
                                "An identifier candidate column has data quality metrics that "
                                "may impair its use as a stable key."
                            ),
                            category=FindingCategory.QUALITY,
                            severity=severity,
                            source=FindingSource.QUALITY_ENGINE,
                            confidence=min(1.0, 0.5 + max(completeness, uniqueness) * 0.5),
                            business_impact=self._resolve_business_impact(severity),
                            affected_workbook=workbook_knowledge_model.file_name,
                            affected_sheets=[sheet_name],
                            affected_columns=[column_name],
                            evidence=[
                                self.finding_builder.build_evidence(
                                    description="Identifier quality evidence.",
                                    detail="; ".join(evidence_lines),
                                    confidence=min(
                                        1.0, 0.5 + max(completeness, uniqueness) * 0.5
                                    ),
                                    metadata={
                                        "sheet": sheet_name,
                                        "column": column_name,
                                        "role": role,
                                        "completeness": completeness,
                                        "uniqueness": uniqueness,
                                    },
                                )
                            ],
                            recommendations=[
                                self.finding_builder.build_recommendation(
                                    summary=(
                                        "Review the identifier column data quality and ensure "
                                        "that the column can support stable entity mapping."
                                    ),
                                    action=(
                                        "Investigate missing or duplicated values and adjust "
                                        "identifier selection or data cleansing strategy."
                                    ),
                                    priority=self._resolve_business_impact(severity),
                                )
                            ],
                            metadata={
                                "sheet": sheet_name,
                                "column": column_name,
                                "role": role,
                                "completeness": completeness,
                                "uniqueness": uniqueness,
                            },
                        )
                    )

        return findings

    def _build_relationship_integrity_finding(
        self,
        relationship: Dict[str, object],
        workbook_name: Optional[str],
        sheet_issues: Dict[str, List[str]],
    ) -> Optional[Finding]:
        score = float(relationship.get("score", 0.0))
        possible_fk = bool(relationship.get("possible_foreign_key", False))
        relationship_type = relationship.get("type", "Relationship")
        parent = relationship.get("parent", {})
        child = relationship.get("child", {})
        parent_sheet = parent.get("sheet")
        child_sheet = child.get("sheet")

        if not relationship.get("relationship_id"):
            return None

        severity = self._resolve_severity(score, possible_fk, sheet_issues)
        confidence = self._resolve_confidence(score, possible_fk, sheet_issues)
        evidence_lines = [
            f"Relationship type: {relationship_type}",
            f"Score: {score:.2f}",
            f"Possible foreign key: {'yes' if possible_fk else 'no'}",
        ]
        if parent_sheet and child_sheet:
            evidence_lines.append(
                f"Parent sheet: {parent_sheet}; Child sheet: {child_sheet}"
            )
        if sheet_issues.get("duplicate"):
            evidence_lines.append("Duplicate rule findings align with relationship risk.")
        if sheet_issues.get("missing"):
            evidence_lines.append("Missing value findings align with relationship risk.")
        if sheet_issues.get("invalid"):
            evidence_lines.append("Invalid value findings align with relationship risk.")
        evidence_lines.extend(
            [
                f"Evidence: {line}"
                for line in relationship.get("evidence", [])
                if isinstance(line, str)
            ]
        )

        title = (
            f"Relationship integrity finding for '{parent_sheet}' and '{child_sheet}'"
        )
        if possible_fk and score >= 0.85:
            title = (
                f"Strong foreign key candidate relationship between '{parent_sheet}' "
                f"and '{child_sheet}'"
            )
        elif score < 0.65:
            title = (
                f"Weak relationship candidate between '{parent_sheet}' and '{child_sheet}'"
            )

        return self.finding_builder.build(
            title=title,
            summary=(
                "This relationship was inferred from workbook knowledge and has "
                "data integrity implications that should be validated before "
                "cross-sheet consumption."
            ),
            category=FindingCategory.QUALITY,
            severity=severity,
            source=FindingSource.QUALITY_ENGINE,
            confidence=confidence,
            business_impact=self._resolve_business_impact(severity),
            affected_workbook=workbook_name,
            affected_sheets=list(
                {parent_sheet, child_sheet} - {None}
            ),
            affected_columns=self._extract_relationship_columns(parent, child),
            evidence=[
                self.finding_builder.build_evidence(
                    description="Relationship integrity evidence.",
                    detail="; ".join(evidence_lines),
                    confidence=confidence,
                    metadata={
                        "relationship_id": relationship.get("relationship_id"),
                        "parent": parent,
                        "child": child,
                        "possible_foreign_key": possible_fk,
                        "sheet_issues": sheet_issues,
                    },
                )
            ],
            recommendations=[
                self.finding_builder.build_recommendation(
                    summary=self._resolve_relationship_recommendation(
                        possible_fk, score
                    ),
                    action=self._resolve_relationship_action(
                        possible_fk, score
                    ),
                    priority=self._resolve_business_impact(severity),
                )
            ],
            metadata={
                "relationship_id": relationship.get("relationship_id"),
                "type": relationship_type,
                "score": score,
                "possible_foreign_key": possible_fk,
                "parent": parent,
                "child": child,
                "sheet_issues": sheet_issues,
            },
        )

    def _relationship_sheet_issues(
        self,
        sheet_summary: Dict[str, Dict[str, List[RuleResult]]],
        parent_sheet: Optional[str],
        child_sheet: Optional[str],
    ) -> Dict[str, List[str]]:
        issues: Dict[str, List[str]] = {"missing": [], "duplicate": [], "invalid": []}
        for sheet in [parent_sheet, child_sheet]:
            if not sheet:
                continue
            groups = sheet_summary.get(sheet, {})
            for issue_type in ["missing", "duplicate", "invalid"]:
                issues[issue_type].extend([r.rule_name for r in groups.get(issue_type, [])])
        return issues

    def _has_sheet_issues(self, sheet_issues: Dict[str, List[str]]) -> bool:
        return any(bool(values) for values in sheet_issues.values())

    def _collect_columns_from_rules(
        self, groups: Dict[str, List[RuleResult]]
    ) -> List[str]:
        columns = set()
        for group in groups.values():
            for rr in group:
                try:
                    columns.update(rr.dataframe.columns)
                except Exception:
                    pass
        return sorted(columns)

    def _extract_relationship_columns(
        self,
        parent: Dict[str, object],
        child: Dict[str, object],
    ) -> List[str]:
        columns: List[str] = []
        if parent.get("column"):
            columns.append(parent["column"])
        if child.get("column") and child["column"] not in columns:
            columns.append(child["column"])
        return columns

    def _resolve_severity(
        self,
        score: float,
        possible_fk: bool,
        sheet_issues: Dict[str, List[str]],
    ) -> FindingSeverity:
        if score >= 0.85 and possible_fk:
            return FindingSeverity.HIGH
        if sheet_issues.get("duplicate") or sheet_issues.get("missing"):
            return FindingSeverity.HIGH
        if score >= 0.65:
            return FindingSeverity.MEDIUM
        return FindingSeverity.LOW

    def _resolve_confidence(
        self,
        score: float,
        possible_fk: bool,
        sheet_issues: Dict[str, List[str]],
    ) -> float:
        confidence = score
        if possible_fk:
            confidence = min(1.0, confidence + 0.05)
        if sheet_issues.get("duplicate") or sheet_issues.get("missing"):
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

    def _resolve_relationship_recommendation(
        self,
        possible_fk: bool,
        score: float,
    ) -> str:
        if possible_fk and score >= 0.85:
            return (
                "Validate referential integrity and use this relationship as a "
                "data integration anchor if appropriate."
            )
        if score >= 0.65:
            return (
                "Review this inferred relationship and confirm its cross-sheet "
                "business semantics."
            )
        return (
            "Validate this weak relationship candidate before relying on it for "
            "data consolidation."
        )

    def _resolve_relationship_action(
        self,
        possible_fk: bool,
        score: float,
    ) -> Optional[str]:
        if possible_fk and score >= 0.85:
            return (
                "Confirm foreign key consistency and mark the relationship as "
                "an integration candidate."
            )
        if score >= 0.65:
            return (
                "Confirm the worksheets are linked by this relationship and "
                "check for referential integrity risks."
            )
        return (
            "Investigate whether this inferred relationship is valid and "
            "usable for reporting or migration."
        )
