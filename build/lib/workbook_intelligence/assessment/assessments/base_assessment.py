"""
base_assessment.py
----------------------------------------
Abstract base class for all assessments.
Excel Workbook Intelligence Platform
"""

from abc import ABC, abstractmethod
from typing import List

from workbook_intelligence.assessment.assessment_context import AssessmentContext


class BaseAssessment(ABC):
    """
    Abstract base class defining the assessment contract.

    Every assessment inherits from BaseAssessment.

    Responsibilities:
    - Define public assess(...) method
    - Provide protected extension points
    - Isolate business logic in _run()
    """

    def assess(self, context: AssessmentContext) -> List[object]:
        """
        Execute assessment.

        Args:
            context: AssessmentContext containing all execution state.

        Returns:
            List of assessment results.
        """
        return self._run(context)

    @abstractmethod
    def _run(self, context: AssessmentContext) -> List[object]:
        """
        Protected abstract method for assessment implementation.

        Subclasses override _run() to implement business logic.

        Args:
            context: AssessmentContext containing all execution state.

        Returns:
            List of assessment results.
        """
        pass
