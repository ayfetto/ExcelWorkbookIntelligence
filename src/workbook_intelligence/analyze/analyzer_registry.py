"""
analyzer_registry.py
----------------------------------------
Manages analyzer registration and execution ordering.
Excel Anomaly Detector
"""

from typing import List

from workbook_intelligence.analyze.finding_builder import FindingBuilder
from workbook_intelligence.analyze.analyzers.base_analyzer import BaseAnalyzer
from workbook_intelligence.analyze.analyzers.data_integrity_analyzer import (
    DataIntegrityAnalyzer,
)
from workbook_intelligence.analyze.analyzers.identifier_analyzer import IdentifierAnalyzer
from workbook_intelligence.analyze.analyzers.relationship_analyzer import (
    RelationshipAnalyzer,
)
from workbook_intelligence.analyze.analyzers.rule_analyzer import RuleAnalyzer


class AnalyzerRegistry:
    def __init__(self, finding_builder: FindingBuilder | None = None) -> None:
        self.finding_builder = finding_builder or FindingBuilder()
        self._analyzers: List[BaseAnalyzer] = []
        self._register_default_analyzers()

    def _register_default_analyzers(self) -> None:
        self._analyzers.extend(
            [
                RuleAnalyzer(self.finding_builder),
                IdentifierAnalyzer(self.finding_builder),
                RelationshipAnalyzer(self.finding_builder),
                DataIntegrityAnalyzer(self.finding_builder),
            ]
        )

    def register(self, analyzer: BaseAnalyzer) -> None:
        self._analyzers.append(analyzer)

    def get_analyzers(self) -> List[BaseAnalyzer]:
        return list(self._analyzers)
