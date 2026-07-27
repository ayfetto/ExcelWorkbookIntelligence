"""
explanation_repository.py
----------------------------------------
In-memory repository for Explanation domain objects.
Excel Anomaly Detector
"""

from typing import Dict, List, Optional

from workbook_intelligence.core.explanations.explanation import Explanation


class ExplanationRepository:
    def __init__(self) -> None:
        self._explanations: Dict[str, Explanation] = {}

    def add(self, explanation: Explanation) -> None:
        if explanation.explanation_id in self._explanations:
            raise ValueError(
                f"Explanation with id '{explanation.explanation_id}' already exists."
            )
        self._explanations[explanation.explanation_id] = explanation

    def list(self) -> List[Explanation]:
        return list(self._explanations.values())

    def get_by_id(self, explanation_id: str) -> Optional[Explanation]:
        return self._explanations.get(explanation_id)

    def get_by_finding(self, finding_id: str) -> List[Explanation]:
        return [
            explanation
            for explanation in self._explanations.values()
            if explanation.finding_id == finding_id
        ]
