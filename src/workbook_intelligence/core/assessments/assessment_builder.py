"""
assessment_builder.py
----------------------------------------
Fluent builder for Assessment domain objects.
Excel Workbook Intelligence Platform
"""

from datetime import datetime, timezone
from typing import List

from workbook_intelligence.core.assessments.assessment import Assessment


class AssessmentBuilder:
    """
    Fluent builder for creating immutable Assessment objects.

    Validates required fields before building.
    """

    def __init__(self):
        self._assessment_id = None
        self._name = None
        self._score = None
        self._severity = None
        self._summary = None
        self._details = None
        self._recommendations = []
        self._generated_at = None

    def with_assessment_id(self, assessment_id: str) -> "AssessmentBuilder":
        """Set the assessment ID."""
        self._assessment_id = assessment_id
        return self

    def with_name(self, name: str) -> "AssessmentBuilder":
        """Set the assessment name."""
        self._name = name
        return self

    def with_score(self, score: float) -> "AssessmentBuilder":
        """Set the assessment score."""
        self._score = score
        return self

    def with_severity(self, severity: str) -> "AssessmentBuilder":
        """Set the assessment severity."""
        self._severity = severity
        return self

    def with_summary(self, summary: str) -> "AssessmentBuilder":
        """Set the assessment summary."""
        self._summary = summary
        return self

    def with_details(self, details: str) -> "AssessmentBuilder":
        """Set the assessment details."""
        self._details = details
        return self

    def with_recommendations(self, recommendations: List[str]) -> "AssessmentBuilder":
        """Set the assessment recommendations."""
        self._recommendations = recommendations if recommendations else []
        return self

    def with_generated_at(self, generated_at: datetime) -> "AssessmentBuilder":
        """Set the generated_at timestamp."""
        self._generated_at = generated_at
        return self

    def build(self) -> Assessment:
        """
        Build the Assessment.

        Raises ValueError if required fields are missing.
        """
        required_fields = {
            "assessment_id": self._assessment_id,
            "name": self._name,
            "score": self._score,
            "severity": self._severity,
            "summary": self._summary,
            "details": self._details,
            "generated_at": self._generated_at,
        }

        missing_fields = [name for name, value in required_fields.items() if value is None]
        if missing_fields:
            raise ValueError(f"Missing required fields: {', '.join(missing_fields)}")

        return Assessment(
            assessment_id=self._assessment_id,
            name=self._name,
            score=self._score,
            severity=self._severity,
            summary=self._summary,
            details=self._details,
            recommendations=self._recommendations,
            generated_at=self._generated_at,
        )
