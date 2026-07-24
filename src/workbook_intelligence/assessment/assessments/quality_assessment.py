"""
quality_assessment.py
----------------------------------------
Evaluates workbook data quality.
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


class QualityAssessment(BaseAssessment):
    """
    Evaluates workbook data quality.

    Assessed dimensions:
    - Data completeness
    - Data quality issues (duplicates, nulls, etc.)
    - Schema consistency
    - Structural integrity

    Generates one Assessment with quality score.
    """

    def _run(self, context: AssessmentContext) -> List[object]:
        """
        Execute quality assessment.

        Args:
            context: AssessmentContext with access to findings.

        Returns:
            List containing one Assessment.
        """
        findings = context.finding_repository.list()

        score = ScoreCalculator.calculate_quality_score(findings)
        severity = ScoreCalculator.severity_from_score(score)

        summary = self._generate_summary(score, findings)
        details = self._generate_details(score, findings)
        recommendations = self._generate_recommendations(score, findings)

        assessment = (
            AssessmentBuilder()
            .with_assessment_id(Assessment.create_id())
            .with_name("Data Quality Assessment")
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
        """Generate quality assessment summary."""
        if score >= 80:
            return "Data quality is good. Minor issues detected."
        elif score >= 60:
            return "Data quality needs attention. Several issues identified."
        elif score >= 40:
            return "Data quality is concerning. Multiple significant issues found."
        else:
            return "Data quality is critical. Immediate action required."

    def _generate_details(self, score: float, findings: List) -> str:
        """Generate detailed quality assessment findings."""
        quality_findings = [
            f for f in findings
            if f.category in (FindingCategory.QUALITY, FindingCategory.SCHEMA, FindingCategory.STRUCTURAL)
        ]

        critical_count = sum(1 for f in quality_findings if f.severity == FindingSeverity.CRITICAL)
        high_count = sum(1 for f in quality_findings if f.severity == FindingSeverity.HIGH)
        medium_count = sum(1 for f in quality_findings if f.severity == FindingSeverity.MEDIUM)

        details_parts = [
            f"Quality Score: {score:.1f}/100",
            f"Critical Issues: {critical_count}",
            f"High Issues: {high_count}",
            f"Medium Issues: {medium_count}",
        ]

        if critical_count > 0:
            details_parts.append("Critical data quality issues require immediate remediation.")
        if high_count > 0:
            details_parts.append("High-severity quality issues impact data reliability.")

        return " ".join(details_parts)

    def _generate_recommendations(self, score: float, findings: List) -> List[str]:
        """Generate quality improvement recommendations."""
        recommendations = []

        quality_findings = [
            f for f in findings
            if f.category in (FindingCategory.QUALITY, FindingCategory.SCHEMA, FindingCategory.STRUCTURAL)
        ]

        critical_count = sum(1 for f in quality_findings if f.severity == FindingSeverity.CRITICAL)
        high_count = sum(1 for f in quality_findings if f.severity == FindingSeverity.HIGH)

        if critical_count > 0:
            recommendations.append("Address critical quality issues as highest priority.")

        if high_count > 0:
            recommendations.append("Develop data quality improvement plan for high-severity issues.")

        if score < 40:
            recommendations.extend([
                "Establish data quality governance framework.",
                "Implement data validation rules.",
                "Review data collection and entry processes.",
                "Consider data cleansing initiative.",
            ])
        elif score < 60:
            recommendations.extend([
                "Strengthen data validation procedures.",
                "Implement completeness checks.",
                "Document data quality standards.",
            ])
        elif score < 80:
            recommendations.append("Continue monitoring data quality metrics.")

        return recommendations


from workbook_intelligence.core.assessments.assessment import Assessment
