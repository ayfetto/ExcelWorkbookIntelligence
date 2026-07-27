"""
reporting_engine.py
----------------------------------------
Engine for aggregating platform outputs into a Report.
Excel Workbook Intelligence Platform
"""

from datetime import datetime, timezone
from typing import Any, Dict, List

from workbook_intelligence.analyze.finding_repository import FindingRepository
from workbook_intelligence.core.assessments.assessment_repository import AssessmentRepository
from workbook_intelligence.core.decisions.decision_repository import DecisionRepository
from workbook_intelligence.core.explanations.explanation_repository import ExplanationRepository
from workbook_intelligence.core.findings.enums import FindingSeverity
from workbook_intelligence.core.report.report import Report
from workbook_intelligence.core.report.report_builder import ReportBuilder


class ReportingEngine:
    """
    Orchestrator for aggregating platform outputs into a single Report.

    Responsibilities:
    - Consume all repositories (Findings, Explanations, Assessments, Decisions)
    - Aggregate summary information
    - Produce one immutable Report

    No business calculations, scoring, or decision logic.
    Aggregation only.
    """

    def generate_report(
        self,
        workbook_name: str,
        finding_repository: FindingRepository,
        explanation_repository: ExplanationRepository,
        assessment_repository: AssessmentRepository,
        decision_repository: DecisionRepository,
    ) -> Report:
        """
        Generate comprehensive report from all repositories.

        Args:
            workbook_name: Name of the analyzed workbook.
            finding_repository: Findings from analysis phase.
            explanation_repository: Explanations from explain phase.
            assessment_repository: Assessments from assessment phase.
            decision_repository: Decisions from decision phase.

        Returns:
            Immutable Report object.
        """
        findings = finding_repository.list()
        findings = self._filter_reportable_findings(findings)
        explanations = explanation_repository.list()
        assessments = assessment_repository.list()
        decisions = decision_repository.list()

        executive_summary = self._generate_executive_summary(
            assessments, decisions, findings
        )
        workbook_summary = self._generate_workbook_summary(findings, explanations)
        assessment_summary = self._generate_assessment_summary(assessments)
        decision_summary = self._generate_decision_summary(decisions)
        findings_summary = self._generate_findings_summary(findings)
        explanations_summary = self._generate_explanations_summary(explanations)
        prioritized_actions = self._generate_prioritized_actions(
            decisions, findings, assessments
        )
        metadata = self._generate_metadata(
            workbook_name, findings, explanations, assessments, decisions
        )

        report = (
            ReportBuilder()
            .with_report_id(Report.create_id())
            .with_generated_at(datetime.now(timezone.utc))
            .with_workbook_name(workbook_name)
            .with_executive_summary(executive_summary)
            .with_workbook_summary(workbook_summary)
            .with_assessment_summary(assessment_summary)
            .with_decision_summary(decision_summary)
            .with_findings_summary(findings_summary)
            .with_explanations_summary(explanations_summary)
            .with_prioritized_actions(prioritized_actions)
            .with_metadata(metadata)
            .build()
        )

        return report

    @staticmethod
    def _filter_reportable_findings(findings: List) -> List:
        """Exclude findings explicitly marked as non-reportable."""
        filtered_findings = []
        for finding in findings:
            metadata = getattr(finding, "metadata", {}) or {}
            if metadata.get("include_in_report", True):
                filtered_findings.append(finding)
        return filtered_findings

    def _generate_executive_summary(self, assessments: List, decisions: List, findings: List) -> str:
        """Generate executive summary from top-level metrics."""
        health_score = None
        approval_decision = None

        for assessment in assessments:
            if "Health" in assessment.name:
                health_score = assessment.score

        for decision in decisions:
            if "Approved" in decision.title:
                approval_decision = decision.status

        if approval_decision == "APPROVED":
            status = "✓ APPROVED for operational use"
        elif any("BLOCK" in d.status for d in decisions):
            status = "✗ BLOCKED - requires immediate remediation"
        else:
            status = "△ CONDITIONAL - requires verification and review"

        finding_count = len(findings)
        critical_count = sum(1 for f in findings if f.severity == FindingSeverity.CRITICAL)

        summary = (
            f"Workbook Assessment: {status}\n"
            f"Health Score: {health_score:.1f}/100\n"
            f"Critical Issues: {critical_count} of {finding_count} findings"
        )

        return summary

    def _generate_workbook_summary(self, findings: List, explanations: List) -> Dict[str, Any]:
        """Aggregate workbook-level findings."""
        severity_breakdown = {}
        for finding in findings:
            severity = finding.severity
            severity_breakdown[severity] = severity_breakdown.get(severity, 0) + 1

        category_breakdown = {}
        for finding in findings:
            category = finding.category
            category_breakdown[category] = category_breakdown.get(category, 0) + 1

        return {
            "total_findings": len(findings),
            "total_explanations": len(explanations),
            "severity_breakdown": severity_breakdown,
            "category_breakdown": category_breakdown,
        }

    def _generate_assessment_summary(self, assessments: List) -> Dict[str, Any]:
        """Aggregate assessment results."""
        summary = {}
        for assessment in assessments:
            summary[assessment.name] = {
                "score": assessment.score,
                "severity": assessment.severity,
                "summary": assessment.summary,
            }
        return summary

    def _generate_decision_summary(self, decisions: List) -> Dict[str, Any]:
        """Aggregate decision results."""
        status_breakdown = {}
        for decision in decisions:
            status = decision.status
            status_breakdown[status] = status_breakdown.get(status, 0) + 1

        return {
            "total_decisions": len(decisions),
            "status_breakdown": status_breakdown,
            "decisions": [
                {
                    "title": d.title,
                    "status": d.status,
                    "priority": d.priority,
                }
                for d in decisions
            ],
        }

    def _generate_findings_summary(self, findings: List) -> Dict[str, Any]:
        """Aggregate finding details."""
        return {
            "total_findings": len(findings),
            "findings": [
                {
                    "finding_id": f.finding_id,
                    "title": f.title,
                    "category": f.category,
                    "severity": f.severity,
                    "confidence": f.confidence,
                }
                for f in findings
            ],
        }

    def _generate_explanations_summary(self, explanations: List) -> Dict[str, Any]:
        """Aggregate explanation details."""
        return {
            "total_explanations": len(explanations),
            "explanations": [
                {
                    "explanation_id": e.explanation_id,
                    "title": e.title,
                    "summary": e.summary,
                }
                for e in explanations
            ],
        }

    def _generate_prioritized_actions(
        self, decisions: List, findings: List, assessments: List
    ) -> List[str]:
        """Generate prioritized action plan."""
        actions = []

        # Add decision-driven actions
        for decision in decisions:
            if decision.status == "BLOCK":
                actions.extend(decision.recommended_actions[:2])
            elif decision.status in ("VERIFICATION_REQUIRED", "REVIEW_REQUIRED"):
                actions.extend(decision.recommended_actions[:1])

        # Add high-priority finding remediation
        critical_findings = [f for f in findings if f.severity == FindingSeverity.CRITICAL]
        if critical_findings:
            actions.append(f"Remediate {len(critical_findings)} critical findings")

        # Add assessment-based improvements
        for assessment in assessments:
            if assessment.score < 70:
                actions.append(f"Improve {assessment.name} (current: {assessment.score:.0f}/100)")

        return actions[:10]

    def _generate_metadata(
        self, workbook_name: str, findings: List, explanations: List, assessments: List, decisions: List
    ) -> Dict[str, Any]:
        """Generate report metadata."""
        return {
            "workbook_name": workbook_name,
            "finding_count": len(findings),
            "explanation_count": len(explanations),
            "assessment_count": len(assessments),
            "decision_count": len(decisions),
            "report_version": "1.0",
            "platform": "Excel Workbook Intelligence Platform",
        }
