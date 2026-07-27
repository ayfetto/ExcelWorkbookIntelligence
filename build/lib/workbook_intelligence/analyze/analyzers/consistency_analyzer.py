"""
consistency_analyzer.py
----------------------------------------
Detects inconsistencies between knowledge and rule outputs.
Excel Anomaly Detector
"""

from typing import List

from workbook_intelligence.analyze.finding_builder import FindingBuilder
from workbook_intelligence.core.findings import Finding
from workbook_intelligence.core.knowledge.workbook_knowledge_model import (
    WorkbookKnowledgeModel,
)
from workbook_intelligence.core.utils.rule_result import RuleResult


class ConsistencyAnalyzer:
    def __init__(self, finding_builder: FindingBuilder) -> None:
        self.finding_builder = finding_builder

    def analyze(
        self,
        workbook_knowledge_model: WorkbookKnowledgeModel,
        rule_results: List[RuleResult],
    ) -> List[Finding]:
        # Placeholder implementation: returns no findings.
        return []
