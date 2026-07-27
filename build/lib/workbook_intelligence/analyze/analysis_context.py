"""
analysis_context.py
----------------------------------------
Encapsulates analyzer execution state for the Analyze Engine.
Excel Anomaly Detector
"""

from dataclasses import dataclass
from typing import Tuple

from workbook_intelligence.analyze.finding_repository import FindingRepository
from workbook_intelligence.core.knowledge.workbook_knowledge_model import (
    WorkbookKnowledgeModel,
)
from workbook_intelligence.core.utils.rule_result import RuleResult


@dataclass(frozen=True)
class AnalysisContext:
    workbook_knowledge_model: WorkbookKnowledgeModel
    rule_results: Tuple[RuleResult, ...]
    finding_repository: FindingRepository
