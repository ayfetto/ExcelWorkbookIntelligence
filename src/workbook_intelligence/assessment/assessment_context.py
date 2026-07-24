"""
assessment_context.py
----------------------------------------
Immutable context for assessment execution.
Excel Workbook Intelligence Platform
"""

from dataclasses import dataclass

from workbook_intelligence.analyze.finding_repository import FindingRepository
from workbook_intelligence.core.assessments.assessment_repository import AssessmentRepository
from workbook_intelligence.core.explanations.explanation_repository import ExplanationRepository


@dataclass(frozen=True)
class AssessmentContext:
    """
    Immutable context encapsulating all state required for assessment execution.

    Passed to all assessments during execution.

    Design supports future expansion without changing signatures.
    """

    finding_repository: FindingRepository
    explanation_repository: ExplanationRepository
    assessment_repository: AssessmentRepository
