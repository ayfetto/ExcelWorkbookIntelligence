from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import UUID, uuid4

from workbook_intelligence.core.findings.evidence import FindingEvidence
from workbook_intelligence.core.findings.enums import (
    FindingCategory,
    FindingSeverity,
    FindingSource,
)
from workbook_intelligence.core.findings.recommendation import FindingRecommendation


@dataclass(frozen=True)
class Finding:
    finding_id: UUID = field(default_factory=uuid4)
    title: str = ""
    summary: str = ""
    category: FindingCategory = FindingCategory.OTHER
    severity: FindingSeverity = FindingSeverity.INFO
    confidence: float = 0.0
    business_impact: Optional[str] = None
    affected_workbook: Optional[str] = None
    affected_sheets: List[str] = field(default_factory=list)
    affected_columns: List[str] = field(default_factory=list)
    affected_rows: Optional[int] = None
    evidence: List[FindingEvidence] = field(default_factory=list)
    recommendations: List[FindingRecommendation] = field(default_factory=list)
    source: FindingSource = FindingSource.OTHER
    metadata: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
