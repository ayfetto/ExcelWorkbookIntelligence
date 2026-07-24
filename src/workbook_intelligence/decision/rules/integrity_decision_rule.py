"""
integrity_decision_rule.py
----------------------------------------
Decision rule: Verification Required when Integrity <70
Excel Workbook Intelligence Platform
"""

from datetime import datetime, timezone
from typing import Optional

from workbook_intelligence.core.decisions.decision import Decision
from workbook_intelligence.core.decisions.decision_builder import DecisionBuilder
from workbook_intelligence.decision.decision_context import DecisionContext
from workbook_intelligence.decision.decision_rule import DecisionRule


class IntegrityDecisionRule(DecisionRule):
    """
    Decision rule: Require verification when Integrity score <70.

    When data integrity concerns exist, require validation before proceeding.
    """

    def _run(self, context: DecisionContext) -> Optional[object]:
        """
        Execute integrity decision rule.

        Returns:
            Decision requiring verification if Integrity <70, None otherwise.
        """
        assessments = context.assessment_repository.list()

        integrity_score = None
        for assessment in assessments:
            if "Integrity" in assessment.name:
                integrity_score = assessment.score
                break

        if integrity_score is None or integrity_score >= 70:
            return None

        decision = (
            DecisionBuilder()
            .with_decision_id(Decision.create_id())
            .with_title("Data Integrity Verification Required")
            .with_status("VERIFICATION_REQUIRED")
            .with_priority("HIGH")
            .with_justification(
                f"Data integrity score is {integrity_score:.1f}/100. "
                "Relationship and identifier consistency requires validation."
            )
            .with_recommended_actions([
                "Verify identifier uniqueness and consistency across worksheets.",
                "Validate relationship definitions and referential integrity.",
                "Test foreign key mappings.",
                "Document integrity validation results.",
                "Address identified inconsistencies.",
                "Re-assess integrity after corrections.",
            ])
            .with_generated_at(datetime.now(timezone.utc))
            .build()
        )

        context.decision_repository.add(decision)
        return decision
