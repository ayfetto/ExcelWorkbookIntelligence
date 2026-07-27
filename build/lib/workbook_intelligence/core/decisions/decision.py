"""
decision.py
----------------------------------------
Decision domain object.
Excel Workbook Intelligence Platform
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List
from uuid import uuid4


@dataclass(frozen=True)
class Decision:
    """
    Immutable domain object representing a business decision.

    Decision converts assessment scores into actionable business directives.
    """

    decision_id: str
    title: str
    status: str
    priority: str
    justification: str
    recommended_actions: List[str]
    generated_at: datetime

    @staticmethod
    def create_id() -> str:
        """Generate a new decision ID."""
        return str(uuid4())
