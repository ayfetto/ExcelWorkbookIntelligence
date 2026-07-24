"""
explanation_builder.py
----------------------------------------
Fluent builder for the Explanation domain.
Excel Anomaly Detector
"""

from __future__ import annotations
from datetime import datetime
from typing import List, Optional, Tuple

from workbook_intelligence.core.explanations.explanation import Explanation


class ExplanationBuilder:
    def __init__(self) -> None:
        self._explanation_id: Optional[str] = None
        self._finding_id: Optional[str] = None
        self._title: Optional[str] = None
        self._summary: Optional[str] = None
        self._technical_details: Optional[str] = None
        self._probable_causes: List[str] = []
        self._business_impact: Optional[str] = None
        self._recommendations: List[str] = []
        self._confidence: Optional[float] = None
        self._generated_at: Optional[datetime] = None

    def with_explanation_id(self, explanation_id: str) -> ExplanationBuilder:
        self._explanation_id = explanation_id
        return self

    def with_finding_id(self, finding_id: str) -> ExplanationBuilder:
        self._finding_id = finding_id
        return self

    def with_title(self, title: str) -> ExplanationBuilder:
        self._title = title
        return self

    def with_summary(self, summary: str) -> ExplanationBuilder:
        self._summary = summary
        return self

    def with_technical_details(self, technical_details: str) -> ExplanationBuilder:
        self._technical_details = technical_details
        return self

    def add_probable_cause(self, probable_cause: str) -> ExplanationBuilder:
        self._probable_causes.append(probable_cause)
        return self

    def with_probable_causes(self, probable_causes: List[str]) -> ExplanationBuilder:
        self._probable_causes = list(probable_causes)
        return self

    def with_business_impact(self, business_impact: str) -> ExplanationBuilder:
        self._business_impact = business_impact
        return self

    def add_recommendation(self, recommendation: str) -> ExplanationBuilder:
        self._recommendations.append(recommendation)
        return self

    def with_recommendations(self, recommendations: List[str]) -> ExplanationBuilder:
        self._recommendations = list(recommendations)
        return self

    def with_confidence(self, confidence: float) -> ExplanationBuilder:
        self._confidence = confidence
        return self

    def with_generated_at(self, generated_at: datetime) -> ExplanationBuilder:
        self._generated_at = generated_at
        return self

    def build(self) -> Explanation:
        if not self._explanation_id:
            raise ValueError("Explanation must have an explanation_id.")
        if not self._finding_id:
            raise ValueError("Explanation must have a finding_id.")
        if not self._title:
            raise ValueError("Explanation must have a title.")
        if not self._summary:
            raise ValueError("Explanation must have a summary.")
        if self._confidence is None:
            raise ValueError("Explanation must have a confidence value.")
        if self._generated_at is None:
            raise ValueError("Explanation must have a generated_at timestamp.")

        return Explanation(
            explanation_id=self._explanation_id,
            finding_id=self._finding_id,
            title=self._title,
            summary=self._summary,
            technical_details=self._technical_details,
            probable_causes=tuple(self._probable_causes),
            business_impact=self._business_impact,
            recommendations=tuple(self._recommendations),
            confidence=self._confidence,
            generated_at=self._generated_at,
        )
