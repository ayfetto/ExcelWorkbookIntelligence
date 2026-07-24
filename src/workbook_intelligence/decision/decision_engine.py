"""
decision_engine.py
----------------------------------------
Engine for orchestrating decision rule execution.
Excel Workbook Intelligence Platform
"""

from workbook_intelligence.core.assessments.assessment_repository import AssessmentRepository
from workbook_intelligence.core.decisions.decision_repository import DecisionRepository
from workbook_intelligence.decision.decision_context import DecisionContext
from workbook_intelligence.decision.rules.approval_decision_rule import ApprovalDecisionRule
from workbook_intelligence.decision.rules.compliance_decision_rule import (
    ComplianceDecisionRule,
)
from workbook_intelligence.decision.rules.health_decision_rule import HealthDecisionRule
from workbook_intelligence.decision.rules.integrity_decision_rule import (
    IntegrityDecisionRule,
)


class DecisionEngine:
    """
    Orchestrator for decision rule execution.

    Responsibilities:
    - Create DecisionContext
    - Execute decision rules sequentially
    - Return populated DecisionRepository

    Architecture mirrors AnalyzeEngine and ExplainEngine.
    """

    def __init__(self):
        self._rules = self._initialize_rules()

    def decide(
        self,
        assessment_repository: AssessmentRepository,
    ) -> DecisionRepository:
        """
        Execute all decision rules.

        Args:
            assessment_repository: Repository containing Assessment results.

        Returns:
            DecisionRepository populated with Decision results.
        """
        decision_repository = DecisionRepository()

        context = DecisionContext(
            assessment_repository=assessment_repository,
            decision_repository=decision_repository,
        )

        for rule in self._rules:
            rule.decide(context)

        return decision_repository

    def _initialize_rules(self):
        """Initialize decision rules in execution order."""
        return [
            HealthDecisionRule(),
            IntegrityDecisionRule(),
            ComplianceDecisionRule(),
            ApprovalDecisionRule(),
        ]
