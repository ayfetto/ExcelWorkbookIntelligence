"""
assessment_registry.py
----------------------------------------
Registry for managing assessment execution order.
Excel Workbook Intelligence Platform
"""

from typing import List

from workbook_intelligence.assessment.assessments.base_assessment import BaseAssessment


class AssessmentRegistry:
    """
    Registry responsible for managing assessment registration and execution order.

    Responsibilities:
    - register assessments
    - expose ordered assessments
    """

    def __init__(self):
        self._assessments: List[BaseAssessment] = []

    def register(self, assessment: BaseAssessment) -> None:
        """Register an assessment for execution."""
        if not assessment:
            raise ValueError("Assessment cannot be None")
        self._assessments.append(assessment)

    def get_assessments(self) -> List[BaseAssessment]:
        """Get all registered assessments in order."""
        return list(self._assessments)
