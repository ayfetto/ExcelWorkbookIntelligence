"""
explain_engine.py
----------------------------------------
Explain Engine orchestration.
Excel Anomaly Detector
"""

from workbook_intelligence.analyze.finding_repository import FindingRepository
from workbook_intelligence.core.explanations.explanation_repository import (
    ExplanationRepository,
)
from workbook_intelligence.explain.explanation_context import ExplanationContext
from workbook_intelligence.explain.explainer_registry import ExplainerRegistry
from workbook_intelligence.explain.explainers.technical_explainer import TechnicalExplainer
from workbook_intelligence.explain.explainers.business_impact_explainer import (
    BusinessImpactExplainer,
)
from workbook_intelligence.explain.explainers.recommendation_explainer import (
    RecommendationExplainer,
)
from workbook_intelligence.explain.explainers.root_cause_explainer import RootCauseExplainer


class ExplainEngine:
    def __init__(self, explainer_registry: ExplainerRegistry | None = None) -> None:
        self.explanation_repository = ExplanationRepository()
        self.explainer_registry = explainer_registry or ExplainerRegistry()
        self._register_default_explainers()

    def _register_default_explainers(self) -> None:
        """Register the default explainers in execution order."""
        self.explainer_registry.register(TechnicalExplainer())
        self.explainer_registry.register(BusinessImpactExplainer())
        self.explainer_registry.register(RecommendationExplainer())
        self.explainer_registry.register(RootCauseExplainer())

    def explain(self, finding_repository: FindingRepository) -> ExplanationRepository:
        context = ExplanationContext(
            finding_repository=finding_repository,
            explanation_repository=self.explanation_repository,
        )

        for explainer in self.explainer_registry.get_explainers():
            explainer.explain(context)

        return self.explanation_repository
