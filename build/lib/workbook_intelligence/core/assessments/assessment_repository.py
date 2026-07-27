"""
assessment_repository.py
----------------------------------------
In-memory repository for Assessment domain objects.
Excel Workbook Intelligence Platform
"""

from typing import List, Optional

from workbook_intelligence.core.assessments.assessment import Assessment


class AssessmentRepository:
    """
    In-memory repository for managing Assessment domain objects.

    Responsibilities:
    - add: store Assessment
    - list: retrieve all Assessments
    - get_by_id: retrieve Assessment by ID
    """

    def __init__(self):
        self._assessments = {}

    def add(self, assessment: Assessment) -> None:
        """Add an assessment to the repository."""
        if not assessment or not assessment.assessment_id:
            raise ValueError("Assessment must have an assessment_id")
        self._assessments[assessment.assessment_id] = assessment

    def list(self) -> List[Assessment]:
        """List all assessments."""
        return list(self._assessments.values())

    def get_by_id(self, assessment_id: str) -> Optional[Assessment]:
        """Get assessment by ID, or None if not found."""
        return self._assessments.get(assessment_id)
