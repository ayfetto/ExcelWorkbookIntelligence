"""
business_impact_explainer.py
----------------------------------------
Generates business impact for Explanation from Finding.
Excel Anomaly Detector
"""

from typing import List

from workbook_intelligence.core.findings.enums import FindingCategory, FindingSeverity
from workbook_intelligence.explain.explainers.base_explainer import BaseExplainer
from workbook_intelligence.explain.explainers.explanation_helper import ExplanationHelper
from workbook_intelligence.explain.explanation_context import ExplanationContext


class BusinessImpactExplainer(BaseExplainer):
    """Generates business impact for Explanation objects based on Finding severity and category."""

    def _run(self, context: ExplanationContext) -> List[object]:
        explanations_updated = []

        for explanation in context.explanation_repository.list():
            # Get the corresponding finding
            finding = ExplanationHelper.find_finding_for_explanation(context, explanation)

            if not finding or explanation.business_impact:
                continue

            business_impact = self._generate_business_impact(finding)
            updated_explanation = ExplanationHelper.update_explanation(
                context, explanation, {"business_impact": business_impact}
            )
            explanations_updated.append(updated_explanation)

        return explanations_updated

    def _generate_business_impact(self, finding) -> str:
        """Generate business impact based on severity, category, and type."""
        severity_impact = self._severity_to_impact(finding.severity)
        category_context = self._category_to_context(finding.category)

        impact_parts = [severity_impact]
        if category_context:
            impact_parts.append(category_context)

        return " ".join(impact_parts)

    def _severity_to_impact(self, severity: FindingSeverity) -> str:
        """Map severity to business impact description."""
        severity_map = {
            FindingSeverity.CRITICAL: "Critical impact on business operations.",
            FindingSeverity.HIGH: "High impact on business functions.",
            FindingSeverity.MEDIUM: "Medium impact on data quality or operations.",
            FindingSeverity.LOW: "Low impact on current business processes.",
            FindingSeverity.INFO: "Informational impact for awareness.",
        }
        return severity_map.get(severity, "Unknown business impact.")

    def _category_to_context(self, category: FindingCategory) -> str:
        """Add category-specific context to business impact."""
        category_context = {
            FindingCategory.QUALITY: "Data quality is at risk.",
            FindingCategory.IDENTIFIER: "Entity identification may be unreliable.",
            FindingCategory.RELATIONSHIP: "Business relationships may be compromised.",
            FindingCategory.SCHEMA: "Data structure inconsistencies detected.",
            FindingCategory.GOVERNANCE: "Governance policies may not be met.",
            FindingCategory.ENTITY: "Entity management is impacted.",
            FindingCategory.PERFORMANCE: "System performance may be affected.",
            FindingCategory.STRUCTURAL: "Workbook structure is inconsistent.",
            FindingCategory.EXPLAINABILITY: "Explainability of data is reduced.",
            FindingCategory.OTHER: "Business impact varies by context.",
        }
        return category_context.get(category, "")
