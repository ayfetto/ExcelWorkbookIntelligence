"""
technical_explainer.py
----------------------------------------
Generates technical details for Explanation from Finding.
Excel Anomaly Detector
"""

from datetime import datetime, timezone
from typing import List
from uuid import uuid4

from workbook_intelligence.core.explanations.explanation_builder import ExplanationBuilder
from workbook_intelligence.explain.explainers.base_explainer import BaseExplainer
from workbook_intelligence.explain.explainers.explanation_helper import ExplanationHelper
from workbook_intelligence.explain.explanation_context import ExplanationContext


class TechnicalExplainer(BaseExplainer):
    """Generates title, summary, and technical_details for Explanation objects."""

    def _run(self, context: ExplanationContext) -> List[object]:
        explanations_created = []

        for finding in context.finding_repository.list():
            # Skip findings that already have explanations
            existing = context.explanation_repository.get_by_finding(str(finding.finding_id))
            if existing:
                continue

            explanation_id = str(uuid4())
            title = self._generate_title(finding)
            summary = self._generate_summary(finding)
            technical_details = self._generate_technical_details(finding)
            confidence = ExplanationHelper.calculate_confidence(finding)

            builder = ExplanationBuilder()
            explanation = (
                builder.with_explanation_id(explanation_id)
                .with_finding_id(str(finding.finding_id))
                .with_title(title)
                .with_summary(summary)
                .with_technical_details(technical_details)
                .with_confidence(confidence)
                .with_generated_at(datetime.now(timezone.utc))
                .build()
            )

            context.explanation_repository.add(explanation)
            explanations_created.append(explanation)

        return explanations_created

    def _generate_title(self, finding) -> str:
        """Generate a technical title for the finding."""
        return f"Technical Analysis: {finding.title}"

    def _generate_summary(self, finding) -> str:
        """Generate a technical summary from the finding."""
        parts = []
        if finding.affected_sheets:
            parts.append(f"Affected sheets: {', '.join(finding.affected_sheets)}")
        if finding.affected_columns:
            parts.append(f"Affected columns: {', '.join(finding.affected_columns)}")
        if finding.affected_rows:
            parts.append(f"Affected rows: {finding.affected_rows}")

        if parts:
            return ". ".join(parts) + "."

        return finding.summary or "Technical analysis of the finding."

    def _generate_technical_details(self, finding) -> str:
        """Generate detailed technical information from evidence."""
        if not finding.evidence:
            return "No technical details available."

        details_parts = []
        for evidence in finding.evidence:
            if evidence.detail:
                details_parts.append(evidence.detail)

        if details_parts:
            return " ".join(details_parts)

        return "Evidence: " + ", ".join(
            e.description for e in finding.evidence if e.description
        )
