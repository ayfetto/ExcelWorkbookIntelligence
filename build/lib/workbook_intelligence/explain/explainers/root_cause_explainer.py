"""
root_cause_explainer.py
----------------------------------------
Generates probable causes for Explanation from Finding.
Excel Anomaly Detector
"""

from typing import List

from workbook_intelligence.core.findings.enums import FindingCategory
from workbook_intelligence.explain.explainers.base_explainer import BaseExplainer
from workbook_intelligence.explain.explainers.explanation_helper import ExplanationHelper
from workbook_intelligence.explain.explanation_context import ExplanationContext


class RootCauseExplainer(BaseExplainer):
    """Generates probable causes for Explanation objects based on Finding characteristics."""

    def _run(self, context: ExplanationContext) -> List[object]:
        explanations_updated = []

        for explanation in context.explanation_repository.list():
            # Get the corresponding finding
            finding = ExplanationHelper.find_finding_for_explanation(context, explanation)

            if not finding or explanation.probable_causes:
                continue

            probable_causes = self._generate_probable_causes(finding)

            updated_explanation = ExplanationHelper.update_explanation(
                context, explanation, {"probable_causes": probable_causes}
            )
            explanations_updated.append(updated_explanation)

        return explanations_updated

    def _generate_probable_causes(self, finding) -> List[str]:
        """Generate probable causes based on finding characteristics."""
        causes = []

        # General causes that apply to most findings
        causes.extend(self._get_general_causes(finding))

        # Category-specific causes
        causes.extend(self._get_category_causes(finding.category))

        return causes

    def _get_general_causes(self, finding) -> List[str]:
        """Get general root causes applicable to most findings."""
        causes = [
            "Data import or ETL issue.",
            "Manual data entry error.",
            "Missing or incomplete data validation.",
            "System or process failure.",
        ]
        return causes

    def _get_category_causes(self, category: FindingCategory) -> List[str]:
        """Get category-specific probable causes."""
        category_causes = {
            FindingCategory.QUALITY: [
                "Incomplete mandatory fields.",
                "Duplicate or conflicting records.",
                "Data format inconsistencies.",
                "Null or invalid values.",
                "Data synchronization failure.",
            ],
            FindingCategory.IDENTIFIER: [
                "Identifier definition inconsistency.",
                "Missing identifier assignment.",
                "Composite identifier misalignment.",
                "Identifier migration inconsistency.",
                "Weak or unstable identifier criteria.",
            ],
            FindingCategory.RELATIONSHIP: [
                "Missing foreign key relationship.",
                "Orphan records without parent reference.",
                "Referential integrity violation.",
                "Relationship definition mismatch.",
                "Cross-sheet consolidation issue.",
            ],
            FindingCategory.SCHEMA: [
                "Schema evolution or change.",
                "Column definition misalignment.",
                "Data type mismatch.",
                "Missing or renamed columns.",
                "Schema migration inconsistency.",
            ],
            FindingCategory.GOVERNANCE: [
                "Policy violation or non-compliance.",
                "Access control misconfiguration.",
                "Audit trail gap or missing.",
                "Governance rule enforcement failure.",
                "Change control violation.",
            ],
            FindingCategory.ENTITY: [
                "Entity definition ambiguity.",
                "Entity consolidation mismatch.",
                "Entity mapping inconsistency.",
                "Missing entity role classification.",
                "Entity boundary misalignment.",
            ],
            FindingCategory.PERFORMANCE: [
                "Query or processing inefficiency.",
                "Large dataset volume causing slowness.",
                "Resource constraint or limitation.",
                "Inefficient data structure.",
                "Unoptimized calculation or aggregation.",
            ],
            FindingCategory.STRUCTURAL: [
                "Workbook structure inconsistency.",
                "Worksheet organization issue.",
                "Header row misalignment.",
                "Range or boundary definition error.",
                "Structural normalization failure.",
            ],
            FindingCategory.EXPLAINABILITY: [
                "Missing or incomplete documentation.",
                "Unclear data lineage or transformation.",
                "Insufficient metadata.",
                "Undocumented business rules.",
                "Poor data dictionary or glossary.",
            ],
        }

        return category_causes.get(category, [])
