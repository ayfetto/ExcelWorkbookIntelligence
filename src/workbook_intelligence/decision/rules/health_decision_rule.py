"""
health_decision_rule.py
----------------------------------------
Decision rule: BLOCK when Health <50
Excel Workbook Intelligence Platform
"""

from datetime import datetime, timezone
from typing import Optional

from workbook_intelligence.core.decisions.decision import Decision
from workbook_intelligence.core.decisions.decision_builder import DecisionBuilder
from workbook_intelligence.decision.decision_context import DecisionContext
from workbook_intelligence.decision.decision_rule import DecisionRule


class HealthDecisionRule(DecisionRule):
    """
    Decision rule: BLOCK workbook usage when Health score <50.

    When workbook health is critically low, block operations pending remediation.
    """

    def _run(self, context: DecisionContext) -> Optional[object]:
        """
        Execute health decision rule.

        Returns:
            Decision with BLOCK status if Health <50, None otherwise.
        """
        assessments = context.assessment_repository.list()

        health_score = None
        for assessment in assessments:
            if "Health" in assessment.name:
                health_score = assessment.score
                break

        if health_score is None or health_score >= 50:
            return None

        decision = (
            DecisionBuilder()
            .with_decision_id(Decision.create_id())
            .with_title("Workbook Usage Blocked")
            .with_status("BLOCK")
            .with_priority("CRITICAL")
            .with_justification(
                f"Workbook health score is {health_score:.1f}/100, below critical threshold of 50. "
                "Workbook must be remediated before use."
            )
            .with_recommended_actions([
                "Do not proceed with workbook usage.",
                "Initiate comprehensive workbook remediation.",
                "Address critical data quality and integrity issues.",
                "Re-assess workbook health after remediation.",
                "Obtain approval before resuming operations.",
            ])
            .with_generated_at(datetime.now(timezone.utc))
            .build()
        )

        context.decision_repository.add(decision)
        return decision
