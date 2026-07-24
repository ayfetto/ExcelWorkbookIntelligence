"""
assessment.py
----------------------------------------
Assessment domain object.
Excel Workbook Intelligence Platform
"""

from dataclasses import dataclass
from datetime import datetime
from typing import List
from uuid import uuid4


@dataclass(frozen=True)
class Assessment:
    """
    Immutable domain object representing a workbook assessment result.

    Assessment produces a score and severity for a specific aspect of workbook quality.
    """

    assessment_id: str
    name: str
    score: float
    severity: str
    summary: str
    details: str
    recommendations: List[str]
    generated_at: datetime

    @staticmethod
    def create_id() -> str:
        """Generate a new assessment ID."""
        return str(uuid4())
