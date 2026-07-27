"""
test_correlation_engine.py
----------------------------------------
Tests du moteur de correlation des Findings.
"""

from datetime import datetime, timezone
from uuid import uuid4

import polars as pl

from workbook_intelligence.core.utils.correlation_engine import CorrelationEngine
from workbook_intelligence.core.utils.rule_result import RuleResult, Severity


def _make_rule_result(
    *,
    rule_name: str,
    record_ids: list[str],
    tags: list[str],
    source_sheet: str = "Sheet1",
) -> RuleResult:
    dataframe = pl.DataFrame({"value": [1, 2]})

    return RuleResult(
        rule_name=rule_name,
        severity=Severity.HIGH,
        dataframe=dataframe,
        description="Regle de test",
        duration_ms=1.0,
        source_sheet=source_sheet,
        rule_version="1.0",
        result_id=uuid4(),
        execution_datetime=datetime.now(timezone.utc),
        metadata={
            "affected_record_ids": record_ids,
            "correlation_tags": tags,
        },
    )


def test_correlations_detect_shared_records_and_metadata():
    engine = CorrelationEngine()

    results = engine.correlate_rule_results(
        [
            _make_rule_result(
                rule_name="FindingA",
                record_ids=["R1", "R2"],
                tags=["customer", "address"],
            ),
            _make_rule_result(
                rule_name="FindingB",
                record_ids=["R2", "R3"],
                tags=["customer"],
            ),
            _make_rule_result(
                rule_name="FindingC",
                record_ids=["R9"],
                tags=["address"],
            ),
        ]
    )

    finding_a = results[0].finding
    finding_b = results[1].finding
    finding_c = results[2].finding

    assert finding_a.correlations
    assert finding_b.correlations
    assert finding_c.correlations

    assert len(finding_a.correlations) == 2
    assert finding_a.correlations[0].correlation_score >= finding_a.correlations[1].correlation_score

    scores = {corr.target_title: corr.correlation_score for corr in finding_a.correlations}
    assert scores["FindingB"] > scores["FindingC"]
    assert finding_a.correlations[0].shared_record_keys == ("R2",)
    assert "customer" in finding_a.correlations[0].shared_metadata_keys


def test_correlations_exposed_from_rule_result_and_finding():
    engine = CorrelationEngine()
    results = engine.correlate_rule_results(
        [
            _make_rule_result(rule_name="FindingOne", record_ids=["R1"], tags=["shared"]),
            _make_rule_result(rule_name="FindingTwo", record_ids=["R1"], tags=["shared"]),
        ]
    )

    assert results[0].correlations == results[0].finding.correlations
    assert results[1].correlations == results[1].finding.correlations
    assert results[0].correlations[0].target_title == "FindingTwo"
    assert results[1].correlations[0].target_title == "FindingOne"
    assert 0.0 <= results[0].correlations[0].correlation_score <= 100.0


def test_findings_without_overlap_remain_unrelated():
    engine = CorrelationEngine()
    results = engine.correlate_rule_results(
        [
            _make_rule_result(
                rule_name="FindingX",
                record_ids=["R100"],
                tags=["alpha"],
                source_sheet="SheetX",
            ),
            _make_rule_result(
                rule_name="FindingY",
                record_ids=["R200"],
                tags=["beta"],
                source_sheet="SheetY",
            ),
        ]
    )

    assert results[0].finding.correlations == ()
    assert results[1].finding.correlations == ()
