"""
compliance_decision_rule.py
----------------------------------------
Decision rule: Compliance Review when Compliance <70
Excel Workbook Intelligence Platform
"""

from datetime import datetime, timezone
from typing import Optional

from workbook_intelligence.core.decisions.decision import Decision
from workbook_intelligence.core.decisions.decision_builder import DecisionBuilder
from workbook_intelligence.decision.decision_context import DecisionContext
from workbook_intelligence.decision.decision_rule import DecisionRule


class ComplianceDecisionRule(DecisionRule):
    """
    Decision rule: Require compliance review when Compliance score <70.

    When compliance concerns exist, require policy review and remediation.
    """

    def _run(self, context: DecisionContext) -> Optional[object]:
        """
        Execute compliance decision rule.

        Returns:
            Decision requiring review if Compliance <70, None otherwise.
        """
        assessments = context.assessment_repository.list()

        compliance_score = None
        for assessment in assessments:
            if "Compliance" in assessment.name:
                compliance_score = assessment.score
                break

        if compliance_score is None or compliance_score >= 70:
            return None

        decision = (
            DecisionBuilder()
            .with_decision_id(Decision.create_id())
            .with_title("Compliance Review Required")
            .with_status("REVIEW_REQUIRED")
            .with_priority("HIGH")
            .with_justification(
                f"Compliance score is {compliance_score:.1f}/100. "
                "Governance policies and rules compliance requires review."
            )
            .with_recommended_actions([
                "Conduct compliance audit against governance policies.",
                "Identify policy violations and gaps.",
                "Develop remediation plan.",
                "Implement corrective actions.",
                "Document compliance improvements.",
                "Re-assess compliance after remediation.",
            ])
            .with_generated_at(datetime.now(timezone.utc))
            .build()
        )

        context.decision_repository.add(decision)
        return decision
