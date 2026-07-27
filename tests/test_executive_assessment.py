"""
test_executive_assessment.py
----------------------------------------
Tests de l'ExecutiveAssessment.
"""

from datetime import datetime, timezone
from uuid import uuid4

import polars as pl

from workbook_intelligence.core.assessments import ExecutiveAssessment
from workbook_intelligence.core.utils.correlation_engine import CorrelationEngine
from workbook_intelligence.core.utils.rule_result import RuleResult, Severity


def _make_rule_result(
    *,
    rule_name: str,
    severity: Severity,
    rows: int,
    recommendation: str,
    affected_record_ids: list[str],
    tags: list[str],
) -> RuleResult:
    dataframe = pl.DataFrame({"value": list(range(rows))})

    return RuleResult(
        rule_name=rule_name,
        severity=severity,
        dataframe=dataframe,
        description=f"Description for {rule_name}",
        duration_ms=1.0,
        source_sheet="Sheet1",
        rule_version="1.0",
        result_id=uuid4(),
        execution_datetime=datetime.now(timezone.utc),
        metadata={
            "recommendation": recommendation,
            "affected_record_ids": affected_record_ids,
            "correlation_tags": tags,
        },
    )


def test_executive_assessment_is_generated_from_findings_only():
    engine = CorrelationEngine()
    results = engine.correlate_rule_results(
        [
            _make_rule_result(
                rule_name="CriticalFinding",
                severity=Severity.CRITICAL,
                rows=14,
                recommendation="Fix the critical issue first.",
                affected_record_ids=["R1", "R2"],
                tags=["customer", "identity"],
            ),
            _make_rule_result(
                rule_name="HighFinding",
                severity=Severity.HIGH,
                rows=7,
                recommendation="Review the linked issue soon.",
                affected_record_ids=["R2", "R3"],
                tags=["customer"],
            ),
            _make_rule_result(
                rule_name="LowFinding",
                severity=Severity.LOW,
                rows=1,
                recommendation="Monitor the low-risk issue.",
                affected_record_ids=["R9"],
                tags=["inventory"],
            ),
        ]
    )

    assessment = ExecutiveAssessment.from_findings([result.finding for result in results])

    assert 0.0 <= assessment.health_score <= 100.0
    assert assessment.overall_status in {"Excellent", "Healthy", "Watch", "Critical"}
    assert assessment.total_findings == 3
    assert assessment.top_priorities
    assert assessment.key_risks
    assert assessment.recommended_actions
    assert assessment.correlated_issues
    assert "CriticalFinding" in assessment.top_priorities[0]
    assert any("CriticalFinding" in issue and "HighFinding" in issue for issue in assessment.correlated_issues)


def test_executive_assessment_uses_defaults_for_empty_input():
    assessment = ExecutiveAssessment.from_findings([])

    assert assessment.health_score == 100.0
    assert assessment.overall_status == "Healthy"
    assert assessment.total_findings == 0
    assert assessment.top_priorities == ()
    assert assessment.key_risks == ()
    assert assessment.recommended_actions == ()
    assert assessment.correlated_issues == ()
