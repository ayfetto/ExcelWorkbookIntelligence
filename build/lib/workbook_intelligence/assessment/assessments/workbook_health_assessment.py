"""
workbook_health_assessment.py
----------------------------------------
Evaluates overall workbook health.
Excel Workbook Intelligence Platform
"""

from datetime import datetime, timezone
from typing import List

from workbook_intelligence.assessment.assessment_context import AssessmentContext
from workbook_intelligence.assessment.assessments.base_assessment import BaseAssessment
from workbook_intelligence.assessment.score_calculator import ScoreCalculator
from workbook_intelligence.core.assessments.assessment import Assessment
from workbook_intelligence.core.assessments.assessment_builder import AssessmentBuilder


class WorkbookHealthAssessment(BaseAssessment):
    """
    Evaluates overall workbook health.

    Aggregates:
    - Quality Assessment
    - Integrity Assessment
    - Compliance Assessment

    Generates one Assessment with overall health score.

    Uses weighted average:
    - Quality: 30%
    - Integrity: 35%
    - Compliance: 35%
    """

    def _run(self, context: AssessmentContext) -> List[object]:
        """
        Execute workbook health assessment.

        Args:
            context: AssessmentContext with access to other assessments.

        Returns:
            List containing one Assessment.
        """
        assessments = context.assessment_repository.list()

        quality_score, integrity_score, compliance_score = self._extract_component_scores(
            assessments
        )

        score = ScoreCalculator.calculate_health_score(
            quality_score, integrity_score, compliance_score
        )
        severity = ScoreCalculator.severity_from_score(score)

        summary = self._generate_summary(score, quality_score, integrity_score, compliance_score)
        details = self._generate_details(
            score, quality_score, integrity_score, compliance_score
        )
        recommendations = self._generate_recommendations(
            score, quality_score, integrity_score, compliance_score
        )

        assessment = (
            AssessmentBuilder()
            .with_assessment_id(Assessment.create_id())
            .with_name("Workbook Health Assessment")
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

    def _extract_component_scores(self, assessments: List) -> tuple:
        """
        Extract component scores from assessment repository.

        Returns:
            Tuple of (quality, integrity, compliance) scores.
            Defaults to 50 if component assessment not found.
        """
        quality_score = 50.0
        integrity_score = 50.0
        compliance_score = 50.0

        for assessment in assessments:
            if "Quality" in assessment.name:
                quality_score = assessment.score
            elif "Integrity" in assessment.name:
                integrity_score = assessment.score
            elif "Compliance" in assessment.name:
                compliance_score = assessment.score

        return quality_score, integrity_score, compliance_score

    def _generate_summary(
        self, score: float, quality: float, integrity: float, compliance: float
    ) -> str:
        """Generate workbook health summary."""
        if score >= 80:
            return "Workbook health is excellent. Well-managed data assets."
        elif score >= 70:
            return "Workbook health is good. Minor areas for improvement."
        elif score >= 60:
            return "Workbook health is acceptable. Notable improvement opportunities."
        elif score >= 50:
            return "Workbook health requires attention. Multiple issues warrant remediation."
        else:
            return "Workbook health is critical. Comprehensive review and remediation needed."

    def _generate_details(
        self, score: float, quality: float, integrity: float, compliance: float
    ) -> str:
        """Generate detailed workbook health findings."""
        details_parts = [
            f"Overall Health Score: {score:.1f}/100",
            f"Quality Score: {quality:.1f}/100",
            f"Integrity Score: {integrity:.1f}/100",
            f"Compliance Score: {compliance:.1f}/100",
        ]

        weakest_component = min(
            ("Quality", quality),
            ("Integrity", integrity),
            ("Compliance", compliance),
            key=lambda x: x[1],
        )

        if weakest_component[1] < 50:
            details_parts.append(f"Critical concern: {weakest_component[0]} score below 50.")

        if quality < 70:
            details_parts.append("Quality score indicates significant data quality issues.")
        if integrity < 70:
            details_parts.append("Integrity score suggests relationship or identifier problems.")
        if compliance < 70:
            details_parts.append("Compliance score reflects governance and policy concerns.")

        return " ".join(details_parts)

    def _generate_recommendations(
        self, score: float, quality: float, integrity: float, compliance: float
    ) -> List[str]:
        """Generate comprehensive health improvement recommendations."""
        recommendations = []

        if score < 50:
            recommendations.append("Develop comprehensive workbook remediation strategy.")

        # Prioritize worst-performing dimension
        if quality < integrity and quality < compliance:
            recommendations.append("Prioritize data quality improvements.")
        elif integrity < quality and integrity < compliance:
            recommendations.append("Prioritize data integrity and relationship validation.")
        elif compliance < quality and compliance < integrity:
            recommendations.append("Prioritize compliance and governance improvements.")

        # Add dimension-specific recommendations
        if quality < 70:
            recommendations.append("Execute data quality enhancement program.")
        if integrity < 70:
            recommendations.append("Implement integrity verification and validation procedures.")
        if compliance < 70:
            recommendations.append("Strengthen governance and policy compliance framework.")

        if score < 60:
            recommendations.extend([
                "Allocate resources for comprehensive workbook assessment.",
                "Establish ongoing quality and compliance monitoring.",
                "Document and track remediation progress.",
            ])
        elif score < 75:
            recommendations.extend([
                "Continue addressing identified gaps systematically.",
                "Monitor progress toward health score targets.",
            ])
        else:
            recommendations.append("Maintain current governance and monitoring practices.")

        return recommendations
