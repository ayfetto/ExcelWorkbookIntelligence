"""
decision_context.py
----------------------------------------
Immutable context for decision execution.
Excel Workbook Intelligence Platform
"""

from dataclasses import dataclass

from workbook_intelligence.core.assessments.assessment_repository import AssessmentRepository
from workbook_intelligence.core.decisions.decision_repository import DecisionRepository


@dataclass(frozen=True)
class DecisionContext:
    """
    Immutable context encapsulating all state required for decision execution.

    Passed to all decision rules during execution.

    Design supports future expansion without changing signatures.
    """

    assessment_repository: AssessmentRepository
    decision_repository: DecisionRepository
