"""
finding_builder.py
----------------------------------------
Builder for Findings.
Excel Anomaly Detector

This module centralizes Finding construction to avoid duplication.
"""

from typing import Any, Dict, List, Optional

from workbook_intelligence.core.findings import (
    Finding,
    FindingCategory,
    FindingEvidence,
    FindingRecommendation,
    FindingSeverity,
    FindingSource,
)


class FindingBuilder:
    def build(
        self,
        title: str,
        summary: str,
        category: FindingCategory,
        severity: FindingSeverity,
        source: FindingSource,
        confidence: float = 0.0,
        business_impact: Optional[str] = None,
        affected_workbook: Optional[str] = None,
        affected_sheets: Optional[List[str]] = None,
        affected_columns: Optional[List[str]] = None,
        affected_rows: Optional[int] = None,
        evidence: Optional[List[FindingEvidence]] = None,
        recommendations: Optional[List[FindingRecommendation]] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> Finding:
        return Finding(
            title=title,
            summary=summary,
            category=category,
            severity=severity,
            confidence=confidence,
            business_impact=business_impact,
            affected_workbook=affected_workbook,
            affected_sheets=affected_sheets or [],
            affected_columns=affected_columns or [],
            affected_rows=affected_rows,
            evidence=evidence or [],
            recommendations=recommendations or [],
            source=source,
            metadata=metadata or {},
        )

    def build_evidence(
        self,
        description: str,
        detail: Optional[str] = None,
        confidence: float = 0.0,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> FindingEvidence:
        return FindingEvidence(
            description=description,
            detail=detail,
            confidence=confidence,
            metadata=metadata or {},
        )

    def build_recommendation(
        self,
        summary: str,
        action: Optional[str] = None,
        priority: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None,
    ) -> FindingRecommendation:
        return FindingRecommendation(
            summary=summary,
            action=action,
            priority=priority,
            metadata=metadata or {},
        )
