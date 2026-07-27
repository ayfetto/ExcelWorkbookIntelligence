"""
decision_builder.py
----------------------------------------
Fluent builder for Decision domain objects.
Excel Workbook Intelligence Platform
"""

from datetime import datetime
from typing import List

from workbook_intelligence.core.decisions.decision import Decision


class DecisionBuilder:
    """
    Fluent builder for creating immutable Decision objects.

    Validates required fields before building.
    """

    def __init__(self):
        self._decision_id = None
        self._title = None
        self._status = None
        self._priority = None
        self._justification = None
        self._recommended_actions = []
        self._generated_at = None

    def with_decision_id(self, decision_id: str) -> "DecisionBuilder":
        """Set the decision ID."""
        self._decision_id = decision_id
        return self

    def with_title(self, title: str) -> "DecisionBuilder":
        """Set the decision title."""
        self._title = title
        return self

    def with_status(self, status: str) -> "DecisionBuilder":
        """Set the decision status."""
        self._status = status
        return self

    def with_priority(self, priority: str) -> "DecisionBuilder":
        """Set the decision priority."""
        self._priority = priority
        return self

    def with_justification(self, justification: str) -> "DecisionBuilder":
        """Set the decision justification."""
        self._justification = justification
        return self

    def with_recommended_actions(self, recommended_actions: List[str]) -> "DecisionBuilder":
        """Set the recommended actions."""
        self._recommended_actions = recommended_actions if recommended_actions else []
        return self

    def with_generated_at(self, generated_at: datetime) -> "DecisionBuilder":
        """Set the generated_at timestamp."""
        self._generated_at = generated_at
        return self

    def build(self) -> Decision:
        """
        Build the Decision.

        Raises ValueError if required fields are missing.
        """
        required_fields = {
            "decision_id": self._decision_id,
            "title": self._title,
            "status": self._status,
            "priority": self._priority,
            "justification": self._justification,
            "generated_at": self._generated_at,
        }

        missing_fields = [name for name, value in required_fields.items() if value is None]
        if missing_fields:
            raise ValueError(f"Missing required fields: {', '.join(missing_fields)}")

        return Decision(
            decision_id=self._decision_id,
            title=self._title,
            status=self._status,
            priority=self._priority,
            justification=self._justification,
            recommended_actions=self._recommended_actions,
            generated_at=self._generated_at,
        )
