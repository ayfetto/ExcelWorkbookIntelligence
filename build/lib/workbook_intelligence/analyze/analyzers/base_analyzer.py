"""
base_analyzer.py
----------------------------------------
Defines the common analyzer contract and extension points.
Excel Anomaly Detector
"""

from abc import ABC, abstractmethod
from typing import Any, List

from workbook_intelligence.analyze.analysis_context import AnalysisContext


class BaseAnalyzer(ABC):
    """Base abstraction for Analyze Engine analyzers."""

    def __init__(self, finding_builder: Any) -> None:
        self.finding_builder = finding_builder

    def analyze(self, context: AnalysisContext) -> List[Any]:
        """Public analyzer contract invoked by AnalyzeEngine."""
        self._before_analyze(context)
        findings = self._run(context)
        self._after_analyze(context, findings)
        return findings

    @abstractmethod
    def _run(self, context: AnalysisContext) -> List[Any]:
        """Analyzer-specific execution logic."""
        raise NotImplementedError

    def _before_analyze(self, context: AnalysisContext) -> None:
        """Protected extension point for logging, metrics or timing."""
        return None

    def _after_analyze(
        self,
        context: AnalysisContext,
        findings: List[Any],
    ) -> None:
        """Protected extension point for logging, metrics or timing."""
        return None
