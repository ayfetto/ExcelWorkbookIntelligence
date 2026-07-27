"""
assessment_engine.py
----------------------------------------
Engine for orchestrating assessment execution.
Excel Workbook Intelligence Platform
"""

import logging

from workbook_intelligence.assessment.assessment_context import AssessmentContext
from workbook_intelligence.assessment.assessment_registry import AssessmentRegistry
from workbook_intelligence.assessment.assessments.compliance_assessment import (
    ComplianceAssessment,
)
from workbook_intelligence.assessment.assessments.integrity_assessment import (
    IntegrityAssessment,
)
from workbook_intelligence.assessment.assessments.quality_assessment import (
    QualityAssessment,
)
from workbook_intelligence.assessment.assessments.workbook_health_assessment import (
    WorkbookHealthAssessment,
)
from workbook_intelligence.analyze.finding_repository import FindingRepository
from workbook_intelligence.core.assessments.assessment_repository import AssessmentRepository
from workbook_intelligence.core.explanations.explanation_repository import ExplanationRepository


logger = logging.getLogger(__name__)


class AssessmentEngine:
    """
    Orchestrator for assessment execution.

    Responsibilities:
    - Create AssessmentContext
    - Execute registered assessments sequentially
    - Return populated AssessmentRepository

    Architecture mirrors AnalyzeEngine and ExplainEngine.
    """

    def __init__(self):
        self._registry = AssessmentRegistry()
        self._register_default_assessments()

    def assess(
        self,
        finding_repository: FindingRepository,
        explanation_repository: ExplanationRepository,
    ) -> AssessmentRepository:
        """
        Execute all registered assessments.

        Args:
            finding_repository: Repository containing Findings from analysis phase.
            explanation_repository: Repository containing Explanations from explain phase.

        Returns:
            AssessmentRepository populated with Assessment results.
        """
        assessment_repository = AssessmentRepository()

        context = AssessmentContext(
            finding_repository=finding_repository,
            explanation_repository=explanation_repository,
            assessment_repository=assessment_repository,
        )

        for assessment in self._registry.get_assessments():
            assessment.assess(context)
            logger.info("Assessment completed for %s", assessment.__class__.__name__)

        return assessment_repository

    def _register_default_assessments(self) -> None:
        """Register default assessments in execution order."""
        self._registry.register(QualityAssessment())
        self._registry.register(IntegrityAssessment())
        self._registry.register(ComplianceAssessment())
        self._registry.register(WorkbookHealthAssessment())

