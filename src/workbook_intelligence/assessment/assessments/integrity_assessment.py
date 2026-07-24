"""
integrity_assessment.py
----------------------------------------
Evaluates workbook data integrity.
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


class IntegrityAssessment(BaseAssessment):
    """
    Evaluates workbook data integrity.

    Assessed dimensions:
    - Identifier consistency and uniqueness
    - Relationship validity
    - Referential integrity
    - Cross-sheet consistency

    Generates one Assessment with integrity score.
    """

    def _run(self, context: AssessmentContext) -> List[object]:
        """
        Execute integrity assessment.

        Args:
            context: AssessmentContext with access to findings.

        Returns:
            List containing one Assessment.
        """
        findings = context.finding_repository.list()

        score = ScoreCalculator.calculate_integrity_score(findings)
        severity = ScoreCalculator.severity_from_score(score)

        summary = self._generate_summary(score, findings)
        details = self._generate_details(score, findings)
        recommendations = self._generate_recommendations(score, findings)

        assessment = (
            AssessmentBuilder()
            .with_assessment_id(Assessment.create_id())
            .with_name("Data Integrity Assessment")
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
        """Generate integrity assessment summary."""
        if score >= 85:
            return "Data integrity is excellent. No significant issues detected."
        elif score >= 70:
            return "Data integrity is acceptable. Some concerns warrant attention."
        elif score >= 50:
            return "Data integrity has moderate issues. Review required."
        else:
            return "Data integrity is compromised. Immediate investigation needed."

    def _generate_details(self, score: float, findings: List) -> str:
        """Generate detailed integrity assessment findings."""
        integrity_findings = [
            f for f in findings
            if f.category in (FindingCategory.IDENTIFIER, FindingCategory.RELATIONSHIP)
        ]

        critical_count = sum(1 for f in integrity_findings if f.severity == FindingSeverity.CRITICAL)
        high_count = sum(1 for f in integrity_findings if f.severity == FindingSeverity.HIGH)
        medium_count = sum(1 for f in integrity_findings if f.severity == FindingSeverity.MEDIUM)

        identifier_issues = sum(
            1 for f in integrity_findings if f.category == FindingCategory.IDENTIFIER
        )
        relationship_issues = sum(
            1 for f in integrity_findings if f.category == FindingCategory.RELATIONSHIP
        )

        details_parts = [
            f"Integrity Score: {score:.1f}/100",
            f"Identifier Issues: {identifier_issues}",
            f"Relationship Issues: {relationship_issues}",
            f"Critical Issues: {critical_count}",
            f"High Issues: {high_count}",
        ]

        if critical_count > 0:
            details_parts.append("Critical integrity violations require immediate action.")
        if identifier_issues > 0:
            details_parts.append("Identifier inconsistencies may compromise data consolidation.")
        if relationship_issues > 0:
            details_parts.append("Relationship issues affect cross-sheet data validity.")

        return " ".join(details_parts)

    def _generate_recommendations(self, score: float, findings: List) -> List[str]:
        """Generate integrity improvement recommendations."""
        recommendations = []

        integrity_findings = [
            f for f in findings
            if f.category in (FindingCategory.IDENTIFIER, FindingCategory.RELATIONSHIP)
        ]

        critical_count = sum(1 for f in integrity_findings if f.severity == "CRITICAL")
        high_count = sum(1 for f in integrity_findings if f.severity == "HIGH")

        if critical_count > 0:
            recommendations.append("Resolve critical integrity violations immediately.")

        if high_count > 0:
            recommendations.append("Establish integrity verification process for high-severity issues.")

        if score < 50:
            recommendations.extend([
                "Conduct comprehensive integrity audit.",
                "Implement referential integrity constraints.",
                "Validate identifier mapping across sheets.",
                "Establish data governance for identifiers.",
            ])
        elif score < 70:
            recommendations.extend([
                "Verify identifier uniqueness and consistency.",
                "Review relationship definitions.",
                "Strengthen validation rules.",
            ])
        elif score < 85:
            recommendations.append("Continue monitoring identifier and relationship consistency.")

        return recommendations
