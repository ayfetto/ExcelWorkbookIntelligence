"""
decision_repository.py
----------------------------------------
In-memory repository for Decision domain objects.
Excel Workbook Intelligence Platform
"""

from typing import List, Optional

from workbook_intelligence.core.decisions.decision import Decision


class DecisionRepository:
    """
    In-memory repository for managing Decision domain objects.

    Responsibilities:
    - add: store Decision
    - list: retrieve all Decisions
    - get_by_id: retrieve Decision by ID
    """

    def __init__(self):
        self._decisions = {}

    def add(self, decision: Decision) -> None:
        """Add a decision to the repository."""
        if not decision or not decision.decision_id:
            raise ValueError("Decision must have a decision_id")
        self._decisions[decision.decision_id] = decision

    def list(self) -> List[Decision]:
        """List all decisions."""
        return list(self._decisions.values())

    def get_by_id(self, decision_id: str) -> Optional[Decision]:
        """Get decision by ID, or None if not found."""
        return self._decisions.get(decision_id)
