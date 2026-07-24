"""
report_builder.py
----------------------------------------
Fluent builder for Report domain objects.
Excel Workbook Intelligence Platform
"""

from datetime import datetime
from typing import Any, Dict, List

from workbook_intelligence.core.report.report import Report


class ReportBuilder:
    """
    Fluent builder for creating immutable Report objects.

    Validates required fields before building.
    """

    def __init__(self):
        self._report_id = None
        self._generated_at = None
        self._workbook_name = None
        self._executive_summary = None
        self._workbook_summary = {}
        self._assessment_summary = {}
        self._decision_summary = {}
        self._findings_summary = {}
        self._explanations_summary = {}
        self._prioritized_actions = []
        self._metadata = {}

    def with_report_id(self, report_id: str) -> "ReportBuilder":
        """Set the report ID."""
        self._report_id = report_id
        return self

    def with_generated_at(self, generated_at: datetime) -> "ReportBuilder":
        """Set the generated_at timestamp."""
        self._generated_at = generated_at
        return self

    def with_workbook_name(self, workbook_name: str) -> "ReportBuilder":
        """Set the workbook name."""
        self._workbook_name = workbook_name
        return self

    def with_executive_summary(self, executive_summary: str) -> "ReportBuilder":
        """Set the executive summary."""
        self._executive_summary = executive_summary
        return self

    def with_workbook_summary(self, workbook_summary: Dict[str, Any]) -> "ReportBuilder":
        """Set the workbook summary."""
        self._workbook_summary = workbook_summary if workbook_summary else {}
        return self

    def with_assessment_summary(self, assessment_summary: Dict[str, Any]) -> "ReportBuilder":
        """Set the assessment summary."""
        self._assessment_summary = assessment_summary if assessment_summary else {}
        return self

    def with_decision_summary(self, decision_summary: Dict[str, Any]) -> "ReportBuilder":
        """Set the decision summary."""
        self._decision_summary = decision_summary if decision_summary else {}
        return self

    def with_findings_summary(self, findings_summary: Dict[str, Any]) -> "ReportBuilder":
        """Set the findings summary."""
        self._findings_summary = findings_summary if findings_summary else {}
        return self

    def with_explanations_summary(
        self, explanations_summary: Dict[str, Any]
    ) -> "ReportBuilder":
        """Set the explanations summary."""
        self._explanations_summary = explanations_summary if explanations_summary else {}
        return self

    def with_prioritized_actions(self, prioritized_actions: List[str]) -> "ReportBuilder":
        """Set the prioritized actions."""
        self._prioritized_actions = prioritized_actions if prioritized_actions else []
        return self

    def with_metadata(self, metadata: Dict[str, Any]) -> "ReportBuilder":
        """Set the metadata."""
        self._metadata = metadata if metadata else {}
        return self

    def build(self) -> Report:
        """
        Build the Report.

        Raises ValueError if required fields are missing.
        """
        required_fields = {
            "report_id": self._report_id,
            "generated_at": self._generated_at,
            "workbook_name": self._workbook_name,
            "executive_summary": self._executive_summary,
        }

        missing_fields = [name for name, value in required_fields.items() if value is None]
        if missing_fields:
            raise ValueError(f"Missing required fields: {', '.join(missing_fields)}")

        return Report(
            report_id=self._report_id,
            generated_at=self._generated_at,
            workbook_name=self._workbook_name,
            executive_summary=self._executive_summary,
            workbook_summary=self._workbook_summary,
            assessment_summary=self._assessment_summary,
            decision_summary=self._decision_summary,
            findings_summary=self._findings_summary,
            explanations_summary=self._explanations_summary,
            prioritized_actions=self._prioritized_actions,
            metadata=self._metadata,
        )
