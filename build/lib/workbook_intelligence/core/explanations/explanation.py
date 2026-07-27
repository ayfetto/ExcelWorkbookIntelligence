"""
explanation.py
----------------------------------------
Immutable explanation domain object.
Excel Anomaly Detector
"""

from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Tuple


@dataclass(frozen=True)
class Explanation:
    explanation_id: str
    finding_id: str
    title: str
    summary: str
    technical_details: Optional[str]
    probable_causes: Tuple[str, ...]
    business_impact: Optional[str]
    recommendations: Tuple[str, ...]
    confidence: float
    generated_at: datetime
