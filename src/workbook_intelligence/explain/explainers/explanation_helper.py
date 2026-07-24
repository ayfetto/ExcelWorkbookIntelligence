"""
explanation_helper.py
----------------------------------------
Helper utilities for Explain Engine explainers.
Excel Anomaly Detector
"""

from datetime import datetime, timezone
from typing import Dict, Optional

from workbook_intelligence.core.explanations.explanation import Explanation
from workbook_intelligence.core.explanations.explanation_builder import ExplanationBuilder
from workbook_intelligence.explain.explanation_context import ExplanationContext


class ExplanationHelper:
    """Helper class to reduce duplication across explainers."""

    @staticmethod
    def find_finding_for_explanation(
        context: ExplanationContext, explanation: Explanation
    ) -> Optional[object]:
        """Find the Finding corresponding to an Explanation."""
        for finding in context.finding_repository.list():
            if str(finding.finding_id) == explanation.finding_id:
                return finding
        return None

    @staticmethod
    def update_explanation(
        context: ExplanationContext,
        explanation: Explanation,
        updates: Dict[str, object],
    ) -> Explanation:
        """Update an Explanation with new fields and return the updated version."""
        builder = ExplanationBuilder()
        builder.with_explanation_id(explanation.explanation_id)
        builder.with_finding_id(explanation.finding_id)
        builder.with_title(updates.get("title", explanation.title))
        builder.with_summary(updates.get("summary", explanation.summary))
        builder.with_technical_details(
            updates.get("technical_details", explanation.technical_details)
        )
        builder.with_business_impact(
            updates.get("business_impact", explanation.business_impact)
        )
        builder.with_probable_causes(
            updates.get("probable_causes", list(explanation.probable_causes))
        )
        builder.with_recommendations(
            updates.get("recommendations", list(explanation.recommendations))
        )
        builder.with_confidence(updates.get("confidence", explanation.confidence))
        builder.with_generated_at(
            updates.get("generated_at", explanation.generated_at)
        )

        updated = builder.build()

        # Update in repository
        context.explanation_repository._explanations[explanation.explanation_id] = updated

        return updated

    @staticmethod
    def calculate_confidence(finding) -> float:
        """Calculate confidence for the explanation from the Finding."""
        base_confidence = finding.confidence
        
        # Adjust confidence based on evidence quality
        if finding.evidence:
            # Increase confidence with multiple pieces of evidence
            evidence_boost = min(len(finding.evidence) * 0.05, 0.1)
            return min(1.0, base_confidence + evidence_boost)
        
        return base_confidence

    @staticmethod
    def ensure_all_fields_populated(explanation: Explanation) -> bool:
        """Verify that all required fields are populated in an Explanation."""
        required_fields = {
            "explanation_id": explanation.explanation_id,
            "finding_id": explanation.finding_id,
            "title": explanation.title,
            "summary": explanation.summary,
            "technical_details": explanation.technical_details,
            "business_impact": explanation.business_impact,
            "recommendations": len(explanation.recommendations) > 0,
            "probable_causes": len(explanation.probable_causes) > 0,
            "confidence": explanation.confidence is not None,
            "generated_at": explanation.generated_at is not None,
        }
        
        return all(required_fields.values())
