"""
approval_decision_rule.py
----------------------------------------
Decision rule: Approved when all dimensions >=80
Excel Workbook Intelligence Platform
"""

from datetime import datetime, timezone
from typing import Optional

from workbook_intelligence.core.decisions.decision import Decision
from workbook_intelligence.core.decisions.decision_builder import DecisionBuilder
from workbook_intelligence.decision.decision_context import DecisionContext
from workbook_intelligence.decision.decision_rule import DecisionRule


class ApprovalDecisionRule(DecisionRule):
    """
    Decision rule: Approve workbook usage when all quality dimensions >=80.

    Only grant approval when Quality, Integrity, and Compliance all meet high standards.
    """

    def _run(self, context: DecisionContext) -> Optional[object]:
        """
        Execute approval decision rule.

        Returns:
            Decision with APPROVED status if all dimensions >=80, None otherwise.
        """
        assessments = context.assessment_repository.list()

        scores = {
            "Quality": None,
            "Integrity": None,
            "Compliance": None,
        }

        for assessment in assessments:
            for key in scores.keys():
                if key in assessment.name:
                    scores[key] = assessment.score

        # Only approve if all dimensions assessed and all >=80
        if (
            any(v is None for v in scores.values())
            or any(v < 80 for v in scores.values())
        ):
            return None

        decision = (
            DecisionBuilder()
            .with_decision_id(Decision.create_id())
            .with_title("Workbook Approved for Use")
            .with_status("APPROVED")
            .with_priority("INFO")
            .with_justification(
                f"Workbook meets all quality standards. "
                f"Quality: {scores['Quality']:.1f}, "
                f"Integrity: {scores['Integrity']:.1f}, "
                f"Compliance: {scores['Compliance']:.1f}. "
                "Workbook approved for operational use."
            )
            .with_recommended_actions([
                "Proceed with workbook usage.",
                "Maintain current governance and monitoring practices.",
                "Conduct periodic re-assessments.",
                "Continue data quality oversight.",
                "Document approval decision.",
            ])
            .with_generated_at(datetime.now(timezone.utc))
            .build()
        )

        context.decision_repository.add(decision)
        return decision
