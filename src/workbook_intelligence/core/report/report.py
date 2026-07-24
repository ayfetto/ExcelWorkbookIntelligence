"""
report.py
----------------------------------------
Report domain object.
Excel Workbook Intelligence Platform
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Any, Dict, List
from uuid import uuid4


@dataclass(frozen=True)
class Report:
    """
    Immutable domain object representing a complete workbook assessment report.

    Aggregates findings, explanations, assessments, and decisions.
    """

    report_id: str
    generated_at: datetime
    workbook_name: str
    executive_summary: str
    workbook_summary: Dict[str, Any]
    assessment_summary: Dict[str, Any]
    decision_summary: Dict[str, Any]
    findings_summary: Dict[str, Any]
    explanations_summary: Dict[str, Any]
    prioritized_actions: List[str]
    metadata: Dict[str, Any]

    @staticmethod
    def create_id() -> str:
        """Generate a new report ID."""
        return str(uuid4())
