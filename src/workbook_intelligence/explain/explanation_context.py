"""
explanation_context.py
----------------------------------------
Encapsulates execution state for Explain Engine explainers.
Excel Anomaly Detector
"""

from dataclasses import dataclass

from workbook_intelligence.analyze.finding_repository import FindingRepository
from workbook_intelligence.core.explanations.explanation_repository import (
    ExplanationRepository,
)


@dataclass(frozen=True)
class ExplanationContext:
    finding_repository: FindingRepository
    explanation_repository: ExplanationRepository
