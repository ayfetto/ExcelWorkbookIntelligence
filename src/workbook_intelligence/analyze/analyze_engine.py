"""
analyze_engine.py
----------------------------------------
Analyze Engine orchestration
Excel Anomaly Detector

The AnalyzeEngine orchestrates analyzers and returns a
FindingRepository populated with Findings.
"""

import logging
from typing import List

from workbook_intelligence.core.knowledge.workbook_knowledge_model import (
    WorkbookKnowledgeModel,
)
from workbook_intelligence.core.utils.rule_result import RuleResult
from workbook_intelligence.analyze.analysis_context import AnalysisContext
from workbook_intelligence.analyze.analyzer_registry import AnalyzerRegistry
from workbook_intelligence.analyze.finding_repository import FindingRepository
from workbook_intelligence.analyze.finding_builder import FindingBuilder


logger = logging.getLogger(__name__)


class AnalyzeEngine:
    def __init__(self, analyzer_registry: AnalyzerRegistry | None = None) -> None:
        self.finding_builder = FindingBuilder()
        self.finding_repository = FindingRepository()
        self.analyzer_registry = analyzer_registry or AnalyzerRegistry(self.finding_builder)

    def analyze(
        self,
        workbook_knowledge_model: WorkbookKnowledgeModel,
        rule_results: List[RuleResult],
    ) -> FindingRepository:
        context = AnalysisContext(
            workbook_knowledge_model=workbook_knowledge_model,
            rule_results=tuple(rule_results),
            finding_repository=self.finding_repository,
        )

        for analyzer in self.analyzer_registry.get_analyzers():
            findings = analyzer.analyze(context)
            self.finding_repository.add_findings(findings)
            logger.info(
                "Finding generation completed for %s: %d findings",
                analyzer.__class__.__name__,
                len(findings),
            )

        return self.finding_repository
