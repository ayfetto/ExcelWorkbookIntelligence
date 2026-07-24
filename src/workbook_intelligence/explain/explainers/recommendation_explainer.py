"""
recommendation_explainer.py
----------------------------------------
Generates recommendations for Explanation from Finding.
Excel Anomaly Detector
"""

from typing import List

from workbook_intelligence.core.findings.enums import FindingCategory
from workbook_intelligence.explain.explainers.base_explainer import BaseExplainer
from workbook_intelligence.explain.explainers.explanation_helper import ExplanationHelper
from workbook_intelligence.explain.explanation_context import ExplanationContext


class RecommendationExplainer(BaseExplainer):
    """Generates recommendations for Explanation objects based on Finding category."""

    def _run(self, context: ExplanationContext) -> List[object]:
        explanations_updated = []

        for explanation in context.explanation_repository.list():
            # Get the corresponding finding
            finding = ExplanationHelper.find_finding_for_explanation(context, explanation)

            if not finding or explanation.recommendations:
                continue

            recommendations = self._generate_recommendations(finding)
            updated_explanation = ExplanationHelper.update_explanation(
                context, explanation, {"recommendations": recommendations}
            )
            explanations_updated.append(updated_explanation)

        return explanations_updated

    def _generate_recommendations(self, finding) -> List[str]:
        """Generate recommendations based on finding category."""
        recommendations = []

        # Generic recommendations for all findings
        recommendations.append("Review and address the identified issue.")

        # Category-specific recommendations
        category_recommendations = self._get_category_recommendations(finding.category)
        recommendations.extend(category_recommendations)

        # Source-specific recommendations
        source_recommendations = self._get_source_recommendations(finding.source)
        recommendations.extend(source_recommendations)

        return recommendations

    def _get_category_recommendations(self, category: FindingCategory) -> List[str]:
        """Get category-specific recommendations."""
        recommendations = {
            FindingCategory.QUALITY: [
                "Validate data quality against expected standards.",
                "Implement data cleansing procedures for affected records.",
                "Establish quality control checkpoints.",
            ],
            FindingCategory.IDENTIFIER: [
                "Review and validate identifier definitions across worksheets.",
                "Ensure identifier stability and uniqueness.",
                "Consolidate duplicate identifier candidates.",
            ],
            FindingCategory.RELATIONSHIP: [
                "Verify relationship integrity between worksheets.",
                "Validate foreign key candidates.",
                "Confirm referential consistency.",
            ],
            FindingCategory.SCHEMA: [
                "Review schema consistency across worksheets.",
                "Align column definitions and data types.",
                "Document schema changes.",
            ],
            FindingCategory.GOVERNANCE: [
                "Audit compliance with governance policies.",
                "Implement corrective actions.",
                "Document governance violations.",
            ],
            FindingCategory.ENTITY: [
                "Review entity definitions and mappings.",
                "Validate entity consolidation opportunities.",
                "Update entity management strategy.",
            ],
            FindingCategory.PERFORMANCE: [
                "Analyze performance metrics.",
                "Optimize affected areas.",
                "Monitor ongoing performance.",
            ],
            FindingCategory.STRUCTURAL: [
                "Review workbook structure.",
                "Normalize structural inconsistencies.",
                "Document structural changes.",
            ],
            FindingCategory.EXPLAINABILITY: [
                "Improve documentation of data lineage.",
                "Enhance metadata availability.",
                "Clarify data transformations.",
            ],
        }

        return recommendations.get(category, [])

    def _get_source_recommendations(self, source) -> List[str]:
        """Get source-specific recommendations."""
        from workbook_intelligence.core.findings.enums import FindingSource

        source_recommendations = {
            FindingSource.RULE_ENGINE: [
                "Review rule execution results.",
                "Verify rule configuration.",
            ],
            FindingSource.UNDERSTAND_ENGINE: [
                "Validate structural insights.",
                "Confirm knowledge model accuracy.",
            ],
            FindingSource.RELATIONSHIP_ENGINE: [
                "Review relationship discovery results.",
                "Validate relationship strength scores.",
            ],
            FindingSource.QUALITY_ENGINE: [
                "Investigate quality metrics.",
                "Plan data quality improvements.",
            ],
            FindingSource.GOVERNANCE_ENGINE: [
                "Review governance audit results.",
                "Plan remediation activities.",
            ],
        }

        return source_recommendations.get(source, [])
