"""
compliance_assessment.py
----------------------------------------
Evaluates workbook compliance and governance.
Excel Workbook Intelligence Platform
"""

from datetime import datetime, timezone
from typing import List

from workbook_intelligence.assessment.assessment_context import AssessmentContext
from workbook_intelligence.assessment.assessments.base_assessment import BaseAssessment
from workbook_intelligence.assessment.score_calculator import ScoreCalculator
from workbook_intelligence.core.assessments.assessment import Assessment
from workbook_intelligence.core.assessments.assessment_builder import AssessmentBuilder
from workbook_intelligence.core.findings.enums import FindingCategory, FindingSeverity


class ComplianceAssessment(BaseAssessment):
    """
    Evaluates workbook compliance and governance.

    Assessed dimensions:
    - Compliance with business rules
    - Governance policy adherence
    - Critical and high-severity finding prevalence
    - Entity classification and documentation

    Generates one Assessment with compliance score.
    """

    def _run(self, context: AssessmentContext) -> List[object]:
        """
        Execute compliance assessment.

        Args:
            context: AssessmentContext with access to findings.

        Returns:
            List containing one Assessment.
        """
        findings = context.finding_repository.list()

        score = ScoreCalculator.calculate_compliance_score(findings)
        severity = ScoreCalculator.severity_from_score(score)

        summary = self._generate_summary(score, findings)
        details = self._generate_details(score, findings)
        recommendations = self._generate_recommendations(score, findings)

        assessment = (
            AssessmentBuilder()
            .with_assessment_id(Assessment.create_id())
            .with_name("Compliance Assessment")
            .with_score(score)
            .with_severity(severity)
            .with_summary(summary)
            .with_details(details)
            .with_recommendations(recommendations)
            .with_generated_at(datetime.now(timezone.utc))
            .build()
        )

        context.assessment_repository.add(assessment)
        return [assessment]

    def _generate_summary(self, score: float, findings: List) -> str:
        """Generate compliance assessment summary."""
        if score >= 85:
            return "Compliance posture is strong. Minimal violations detected."
        elif score >= 70:
            return "Compliance is generally adequate. Some policy gaps identified."
        elif score >= 50:
            return "Compliance has notable deficiencies. Policy review recommended."
        else:
            return "Compliance is severely compromised. Urgent policy remediation required."

    def _generate_details(self, score: float, findings: List) -> str:
        """Generate detailed compliance assessment findings."""
        governance_findings = [
            f for f in findings
            if f.category in (FindingCategory.GOVERNANCE, FindingCategory.ENTITY)
        ]

        critical_findings = [f for f in findings if f.severity == FindingSeverity.CRITICAL]
        high_findings = [f for f in findings if f.severity == FindingSeverity.HIGH]

        governance_issues = len(governance_findings)
        critical_count = len(critical_findings)
        high_count = len(high_findings)

        details_parts = [
            f"Compliance Score: {score:.1f}/100",
            f"Governance Issues: {governance_issues}",
            f"Critical Violations: {critical_count}",
            f"High-Severity Issues: {high_count}",
        ]

        if critical_count > 0:
            details_parts.append("Critical compliance violations indicate policy breakdown.")
        if high_count > 0:
            details_parts.append("Multiple high-severity issues suggest systematic compliance gaps.")
        if governance_issues > 0:
            details_parts.append("Governance and entity classification issues require attention.")

        return " ".join(details_parts)

    def _generate_recommendations(self, score: float, findings: List) -> List[str]:
        """Generate compliance improvement recommendations."""
        recommendations = []

        critical_findings = [f for f in findings if f.severity == FindingSeverity.CRITICAL]
        high_findings = [f for f in findings if f.severity == FindingSeverity.HIGH]

        if len(critical_findings) > 0:
            recommendations.append("Address critical compliance violations as emergency priority.")

        if len(high_findings) > 0:
            recommendations.append("Develop compliance remediation plan for high-severity issues.")

        if score < 50:
            recommendations.extend([
                "Establish governance framework and policy documentation.",
                "Implement compliance monitoring and enforcement.",
                "Conduct policy audit and gap analysis.",
                "Define entity classification standards.",
                "Create compliance dashboard and KPIs.",
            ])
        elif score < 70:
            recommendations.extend([
                "Strengthen governance controls and policy enforcement.",
                "Improve compliance documentation and procedures.",
                "Implement compliance monitoring system.",
            ])
        elif score < 85:
            recommendations.extend([
                "Continue compliance monitoring and improvement.",
                "Address remaining policy gaps.",
            ])

        return recommendations
