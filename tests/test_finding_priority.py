"""
test_finding_priority.py
----------------------------------------
Tests de priorisation des Findings.
"""

from datetime import datetime, timezone
from uuid import uuid4

import polars as pl

from workbook_intelligence.core.utils.rule_result import RuleResult, Severity


def _make_rule_result(
    *,
    rule_name: str,
    severity: Severity,
    rows: int,
    metadata: dict | None = None,
    confidence: float = 0.0,
) -> RuleResult:
    dataframe = pl.DataFrame({"value": list(range(rows))})

    return RuleResult(
        rule_name=rule_name,
        severity=severity,
        dataframe=dataframe,
        description="Regle de test",
        duration_ms=1.0,
        source_sheet="TestSheet",
        rule_version="1.0",
        result_id=uuid4(),
        execution_datetime=datetime.now(timezone.utc),
        metadata={
            "confidence": confidence,
            **(metadata or {}),
        },
    )


def test_rule_result_builds_priority_finding_automatically():
    result = _make_rule_result(
        rule_name="PriorityRule",
        severity=Severity.HIGH,
        rows=12,
        confidence=0.4,
    )

    finding = result.finding

    assert finding is not None
    assert 0.0 <= finding.priority_score <= 100.0
    assert finding.priority_level in {"Critical", "High", "Medium", "Low"}
    assert isinstance(finding.ranking_order, int)
    assert finding.ranking_order >= 0
    assert finding.priority == Severity.HIGH.value
    assert finding.recommendation


def test_findings_can_be_sorted_by_priority_score():
    findings = [
        _make_rule_result(rule_name="LowPriority", severity=Severity.LOW, rows=3).finding,
        _make_rule_result(rule_name="HighPriority", severity=Severity.CRITICAL, rows=25).finding,
        _make_rule_result(rule_name="MediumPriority", severity=Severity.MEDIUM, rows=10).finding,
    ]

    sorted_findings = sorted(findings, key=lambda finding: finding.priority_score, reverse=True)

    assert all(
        current.priority_score >= next_item.priority_score
        for current, next_item in zip(sorted_findings, sorted_findings[1:])
    )
    assert sorted_findings[0].ranking_order <= sorted_findings[-1].ranking_order


def test_priority_weights_can_be_configured_via_metadata():
    default_result = _make_rule_result(
        rule_name="DefaultPolicyRule",
        severity=Severity.LOW,
        rows=50,
    )
    custom_result = _make_rule_result(
        rule_name="CustomPolicyRule",
        severity=Severity.LOW,
        rows=50,
        metadata={
            "priority_policy": {
                "severity_weight": 0.05,
                "affected_records_weight": 0.9,
                "confidence_weight": 0.05,
                "record_scale": 10,
            }
        },
    )

    assert custom_result.finding.priority_score > default_result.finding.priority_score
    assert custom_result.finding.ranking_order < default_result.finding.ranking_order


def test_recommendation_uses_metadata_when_available():
    result = _make_rule_result(
        rule_name="MetadataRecommendationRule",
        severity=Severity.MEDIUM,
        rows=4,
        metadata={
            "recommendation": "Use this exact recommendation.",
        },
    )

    assert result.finding.recommendation == "Use this exact recommendation."


def test_recommendation_falls_back_to_generic_default():
    result = _make_rule_result(
        rule_name="DefaultRecommendationRule",
        severity=Severity.CRITICAL,
        rows=1,
    )

    assert result.finding.recommendation
    assert "immediately" in result.finding.recommendation.lower()
