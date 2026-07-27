"""
explainer_registry.py
----------------------------------------
Manages explainer registration and execution order.
Excel Anomaly Detector
"""

from typing import List

from workbook_intelligence.explain.explainers.base_explainer import BaseExplainer


class ExplainerRegistry:
    def __init__(self) -> None:
        self._explainers: List[BaseExplainer] = []

    def register(self, explainer: BaseExplainer) -> None:
        self._explainers.append(explainer)

    def get_explainers(self) -> List[BaseExplainer]:
        return list(self._explainers)
