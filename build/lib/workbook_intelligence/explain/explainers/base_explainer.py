"""
base_explainer.py
----------------------------------------
Defines the common explainer contract and extension points.
Excel Anomaly Detector
"""

from abc import ABC, abstractmethod
from typing import Any, List

from workbook_intelligence.explain.explanation_context import ExplanationContext


class BaseExplainer(ABC):
    """Base abstraction for Explain Engine explainers."""

    def __init__(self) -> None:
        pass

    def explain(self, context: ExplanationContext) -> List[Any]:
        """Public explainer contract invoked by ExplainEngine."""
        self._before_explain(context)
        results = self._run(context)
        self._after_explain(context, results)
        return results

    @abstractmethod
    def _run(self, context: ExplanationContext) -> List[Any]:
        """Explainer-specific execution logic."""
        raise NotImplementedError

    def _before_explain(self, context: ExplanationContext) -> None:
        """Protected extension point for logging, metrics or timing."""
        return None

    def _after_explain(self, context: ExplanationContext, results: List[Any]) -> None:
        """Protected extension point for logging, metrics or timing."""
        return None
