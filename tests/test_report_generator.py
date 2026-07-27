"""
test_report_generator.py
----------------------------------------
Tests du masquage des colonnes techniques dans ReportGenerator
Excel Anomaly Detector
"""

from datetime import datetime, timezone
from uuid import uuid4

import openpyxl
import polars as pl

from workbook_intelligence.core.assessments import ExecutiveAssessment
from workbook_intelligence.core.utils.correlation_engine import CorrelationEngine
from workbook_intelligence.core.utils.report_generator import ReportGenerator
from workbook_intelligence.core.utils.rule_engine_report import RuleEngineReport
from workbook_intelligence.core.utils.rule_result import RuleResult, Severity


def _make_rule_result(dataframe: pl.DataFrame, rule_name: str = "TestRule") -> RuleResult:
    return RuleResult(
        rule_name=rule_name,
        severity=Severity.HIGH,
        dataframe=dataframe,
        description="Regle de test",
        duration_ms=1.0,
        source_sheet="TestSheet",
        rule_version="1.0",
        result_id=uuid4(),
        execution_datetime=datetime.now(timezone.utc),
    )


def test_row_id_column_hidden_from_report(tmp_path):
    df = pl.DataFrame(
        {
            "_row_id": [0, 1],
            "EXTERNAL_CODE": ["EC001", "EC001"],
            "DIST_MSISDN": ["77900001", "77900002"],
        }
    )
    result = _make_rule_result(df, rule_name="ExternalCode_Multiple_MSISDN")
    report = RuleEngineReport(results=[result], errors=[])

    generator = ReportGenerator(output_dir=str(tmp_path))
    output_path = generator.generate(
        report=report,
        source_file_name="test.xlsx",
        analyzed_sheet="TestSheet",
        total_rows_analyzed=2,
    )

    wb = openpyxl.load_workbook(output_path)
    ws = wb["ExternalCode_Multiple_MSISDN"]
    header_row = next(
        row for row in ws.iter_rows(values_only=True) if row and row[0] == "EXTERNAL_CODE"
    )

    assert "_row_id" not in header_row
    assert "EXTERNAL_CODE" in header_row
    assert "DIST_MSISDN" in header_row


def test_missing_columns_column_stays_visible(tmp_path):
    df = pl.DataFrame(
        {
            "_row_id": [0],
            "EXTERNAL_CODE": [""],
            "DIST_MSISDN": ["77900001"],
            "_missing_columns": ["EXTERNAL_CODE"],
        }
    )
    result = _make_rule_result(df, rule_name="Missing_Values")
    report = RuleEngineReport(results=[result], errors=[])

    generator = ReportGenerator(output_dir=str(tmp_path))
    output_path = generator.generate(
        report=report,
        source_file_name="test.xlsx",
        analyzed_sheet="TestSheet",
        total_rows_analyzed=1,
    )

    wb = openpyxl.load_workbook(output_path)
    ws = wb["Missing_Values"]
    header_row = next(
        row for row in ws.iter_rows(values_only=True) if row and "_missing_columns" in row
    )

    assert "_missing_columns" in header_row
    assert "_row_id" not in header_row


def test_report_without_technical_columns_unaffected(tmp_path):
    df = pl.DataFrame(
        {
            "EXTERNAL_CODE": ["EC001", "EC001"],
            "DIST_MSISDN": ["77900001", "77900002"],
        }
    )
    result = _make_rule_result(df, rule_name="ExternalCode_Multiple_MSISDN")
    report = RuleEngineReport(results=[result], errors=[])

    generator = ReportGenerator(output_dir=str(tmp_path))
    output_path = generator.generate(
        report=report,
        source_file_name="test.xlsx",
        analyzed_sheet="TestSheet",
        total_rows_analyzed=2,
    )

    wb = openpyxl.load_workbook(output_path)
    ws = wb["ExternalCode_Multiple_MSISDN"]
    header_row = next(
        row for row in ws.iter_rows(values_only=True) if row and row[0] == "EXTERNAL_CODE"
    )

    assert header_row == ("EXTERNAL_CODE", "DIST_MSISDN")


def test_rule_sheet_displays_available_finding_intelligence(tmp_path):
    dataframe = pl.DataFrame({"EXTERNAL_CODE": ["EC001", "EC002"]})
    result = RuleResult(
        rule_name="FindingIntelligenceRule",
        severity=Severity.HIGH,
        dataframe=dataframe,
        description="Regle de test",
        duration_ms=1.0,
        source_sheet="TestSheet",
        rule_version="1.0",
        metadata={
            "confidence": 0.82,
            "recommendation": "Correct the source data before reuse.",
        },
        result_id=uuid4(),
        execution_datetime=datetime.now(timezone.utc),
    )
    report = RuleEngineReport(results=[result], errors=[])

    output_path = ReportGenerator(output_dir=str(tmp_path)).generate(
        report=report,
        source_file_name="test.xlsx",
        analyzed_sheet="TestSheet",
        total_rows_analyzed=2,
    )

    wb = openpyxl.load_workbook(output_path)
    ws = wb["FindingIntelligenceRule"]
    header_values = {
        row[0]: row[1]
        for row in ws.iter_rows(min_col=1, max_col=2, values_only=True)
        if row[0] is not None
    }

    assert header_values["Finding Priority"] == result.finding.priority_level
    assert header_values["Priority Score"] == f"{result.finding.priority_score:.2f}/100"
    assert header_values["Recommendation"] == "Correct the source data before reuse."
    assert header_values["Confidence"] == "82%"


def test_report_displays_executive_assessment_and_finding_correlations(tmp_path):
    first_result = RuleResult(
        rule_name="CriticalCorrelationRule",
        severity=Severity.CRITICAL,
        dataframe=pl.DataFrame({"EXTERNAL_CODE": ["EC001", "EC002"]}),
        description="Critical correlation test rule",
        duration_ms=1.0,
        source_sheet="TestSheet",
        rule_version="1.0",
        metadata={
            "recommendation": "Resolve the critical issue first.",
            "affected_record_ids": ["R1", "R2"],
            "correlation_tags": ["customer"],
        },
        result_id=uuid4(),
        execution_datetime=datetime.now(timezone.utc),
    )
    second_result = RuleResult(
        rule_name="HighCorrelationRule",
        severity=Severity.HIGH,
        dataframe=pl.DataFrame({"EXTERNAL_CODE": ["EC002"]}),
        description="High correlation test rule",
        duration_ms=1.0,
        source_sheet="TestSheet",
        rule_version="1.0",
        metadata={
            "recommendation": "Resolve the linked issue next.",
            "affected_record_ids": ["R2", "R3"],
            "correlation_tags": ["customer"],
        },
        result_id=uuid4(),
        execution_datetime=datetime.now(timezone.utc),
    )
    correlated_results = CorrelationEngine().correlate_rule_results(
        [first_result, second_result]
    )
    assessment = ExecutiveAssessment.from_findings(
        [result.finding for result in correlated_results]
    )
    report = RuleEngineReport(results=list(correlated_results), errors=[])

    output_path = ReportGenerator(output_dir=str(tmp_path)).generate(
        report=report,
        source_file_name="test.xlsx",
        analyzed_sheet="TestSheet",
        total_rows_analyzed=3,
        executive_assessment=assessment,
    )

    wb = openpyxl.load_workbook(output_path)
    assert "Executive Assessment" in wb.sheetnames

    assessment_values = [
        value
        for row in wb["Executive Assessment"].iter_rows(values_only=True)
        for value in row
        if value is not None
    ]
    assert "Health Score" in assessment_values
    assert f"{assessment.health_score:.2f}/100" in assessment_values
    assert assessment.overall_status in assessment_values
    assert "Top Priorities" in assessment_values
    assert assessment.top_priorities[0] in assessment_values
    assert "Key Risks" in assessment_values
    assert assessment.key_risks[0] in assessment_values
    assert "Recommended Actions" in assessment_values
    assert assessment.recommended_actions[0] in assessment_values
    assert "Correlated Issues" in assessment_values
    assert assessment.correlated_issues[0] in assessment_values

    summary_values = [
        value
        for row in wb["Executive_Summary"].iter_rows(values_only=True)
        for value in row
        if value is not None
    ]
    assert "Health Score" in summary_values
    assert assessment.overall_status in summary_values
    assert assessment.top_priorities[0] in summary_values
    assert assessment.key_risks[0] in summary_values
    assert assessment.recommended_actions[0] in summary_values
    assert assessment.correlated_issues[0] in summary_values

    rule_rows = {
        row[0]: row[1]
        for row in wb["CriticalCorrelationRule"].iter_rows(
            min_col=1,
            max_col=2,
            values_only=True,
        )
        if row[0] is not None
    }
    assert "Finding Correlations" in rule_rows
    assert "HighCorrelationRule" in rule_rows["Finding Correlations"]


def test_valid_records_sheet_present_when_provided(tmp_path):
    result_df = pl.DataFrame(
        {"EXTERNAL_CODE": ["EC001", "EC001"], "DIST_MSISDN": ["1", "2"]}
    )
    result = _make_rule_result(result_df, rule_name="ExternalCode_Multiple_MSISDN")
    report = RuleEngineReport(results=[result], errors=[])

    valid_records = pl.DataFrame(
        {"EXTERNAL_CODE": ["EC002"], "DIST_MSISDN": ["77900003"]}
    )

    generator = ReportGenerator(output_dir=str(tmp_path))
    output_path = generator.generate(
        report=report,
        source_file_name="test.xlsx",
        analyzed_sheet="TestSheet",
        total_rows_analyzed=3,
        valid_records=valid_records,
    )

    wb = openpyxl.load_workbook(output_path)
    assert "Valid_Records" in wb.sheetnames

    ws = wb["Valid_Records"]
    rows = list(ws.iter_rows(values_only=True))
    assert rows[0][:2] == ("Nombre d'enregistrements valides", 1)
    header_row = next(r for r in rows if r and r[0] == "EXTERNAL_CODE")
    assert header_row == ("EXTERNAL_CODE", "DIST_MSISDN")


def test_valid_records_sheet_absent_when_not_provided(tmp_path):
    result_df = pl.DataFrame({"EXTERNAL_CODE": ["EC001"], "DIST_MSISDN": ["1"]})
    result = _make_rule_result(result_df)
    report = RuleEngineReport(results=[result], errors=[])

    generator = ReportGenerator(output_dir=str(tmp_path))
    output_path = generator.generate(
        report=report,
        source_file_name="test.xlsx",
        analyzed_sheet="TestSheet",
        total_rows_analyzed=1,
    )

    wb = openpyxl.load_workbook(output_path)
    assert "Valid_Records" not in wb.sheetnames


def test_valid_records_sheet_empty_case(tmp_path):
    report = RuleEngineReport(results=[], errors=[])
    empty_valid_records = pl.DataFrame({"EXTERNAL_CODE": [], "DIST_MSISDN": []})

    generator = ReportGenerator(output_dir=str(tmp_path))
    output_path = generator.generate(
        report=report,
        source_file_name="test.xlsx",
        analyzed_sheet="TestSheet",
        total_rows_analyzed=0,
        valid_records=empty_valid_records,
    )

    wb = openpyxl.load_workbook(output_path)
    ws = wb["Valid_Records"]
    rows = [r for r in ws.iter_rows(values_only=True) if any(c is not None for c in r)]
    assert any("Aucun enregistrement valide" in str(r[0]) for r in rows)


def test_rule_sheet_names_are_valid_unique_and_keep_full_rule_name(tmp_path):
    df = pl.DataFrame({"EXTERNAL_CODE": ["EC001"], "DIST_MSISDN": ["77900001"]})
    rule_name_1 = "Rule:With/Invalid*Chars?[Collision]_AAAAAAAAAAAAAA"
    rule_name_2 = "Rule:With/Invalid*Chars?[Collision]_BBBBBBBBBBBBBB"

    report = RuleEngineReport(
        results=[
            _make_rule_result(df, rule_name=rule_name_1),
            _make_rule_result(df, rule_name=rule_name_2),
        ],
        errors=[],
    )

    generator = ReportGenerator(output_dir=str(tmp_path))
    output_path = generator.generate(
        report=report,
        source_file_name="test.xlsx",
        analyzed_sheet="TestSheet",
        total_rows_analyzed=1,
    )

    wb = openpyxl.load_workbook(output_path)

    assert len(wb.sheetnames) == len({name.casefold() for name in wb.sheetnames})
    for sheet_name in wb.sheetnames:
        assert len(sheet_name) <= 31
        assert not any(ch in sheet_name for ch in ':\\/?*[]')

    full_rule_names_in_headers = set()
    expected_rule_names = {rule_name_1, rule_name_2}
    for ws in wb.worksheets:
        rule_name_cell = ws["B1"].value
        if rule_name_cell in expected_rule_names:
            full_rule_names_in_headers.add(rule_name_cell)

    assert full_rule_names_in_headers == expected_rule_names


def test_non_reportable_rule_is_excluded_from_generated_report(tmp_path):
    visible_df = pl.DataFrame(
        {
            "EXTERNAL_CODE": ["EC001"],
            "DIST_MSISDN": ["77900001"],
        }
    )
    hidden_df = pl.DataFrame(
        {
            "EXTERNAL_CODE": [""],
            "DIST_MSISDN": ["77900001"],
            "_missing_columns": ["EXTERNAL_CODE"],
        }
    )

    visible_result = _make_rule_result(
        visible_df,
        rule_name="ExternalCode_Multiple_MSISDN",
    )
    hidden_result = RuleResult(
        rule_name="Missing_Values",
        severity=Severity.MEDIUM,
        dataframe=hidden_df,
        description="Regle informationnelle",
        duration_ms=1.0,
        source_sheet="TestSheet",
        rule_version="1.0",
        include_in_report=False,
        result_id=uuid4(),
        execution_datetime=datetime.now(timezone.utc),
    )

    report = RuleEngineReport(results=[visible_result, hidden_result], errors=[])

    generator = ReportGenerator(output_dir=str(tmp_path))
    output_path = generator.generate(
        report=report,
        source_file_name="test.xlsx",
        analyzed_sheet="TestSheet",
        total_rows_analyzed=2,
    )

    wb = openpyxl.load_workbook(output_path)

    assert wb.sheetnames[0] == "Executive_Summary"
    assert "ExternalCode_Multiple_MSISDN" in wb.sheetnames
    assert "Missing_Values" not in wb.sheetnames

    executive_sheet = wb["Executive_Summary"]
    executive_values = [
        value
        for row in executive_sheet.iter_rows(values_only=True)
        for value in row
        if value is not None
    ]
    assert "Missing_Values" not in executive_values

    summary_sheet = wb["Summary"]
    summary_values = [
        value
        for row in summary_sheet.iter_rows(values_only=True)
        for value in row
        if value is not None
    ]
    assert "Missing_Values" not in summary_values

    statistics_sheet = wb["Statistics"]
    statistics_values = [
        value
        for row in statistics_sheet.iter_rows(values_only=True)
        for value in row
        if value is not None
    ]
    assert "Missing_Values" not in statistics_values


def test_executive_summary_sheet_is_first_and_populated(tmp_path):
    df = pl.DataFrame(
        {
            "EXTERNAL_CODE": ["EC001"],
            "DIST_MSISDN": ["77900001"],
        }
    )
    result = _make_rule_result(df, rule_name="ExternalCode_Multiple_MSISDN")
    report = RuleEngineReport(results=[result], errors=[])

    generator = ReportGenerator(output_dir=str(tmp_path))
    output_path = generator.generate(
        report=report,
        source_file_name="test.xlsx",
        analyzed_sheet="Workbook",
        total_rows_analyzed=1,
        workbook_metadata={
            "sheet_names": ["Sheet1", "Sheet2"],
            "sheet_columns": {
                "Sheet1": ["EXTERNAL_CODE", "DIST_MSISDN"],
                "Sheet2": ["EXTERNAL_CODE", "DIST_MSISDN", "ID_NO"],
            },
        },
        workbook_size_bytes=2_048_000,
        rule_visibility_map={"ExternalCode_Multiple_MSISDN": True},
    )

    wb = openpyxl.load_workbook(output_path)

    assert wb.sheetnames[0] == "Executive_Summary"

    ws = wb["Executive_Summary"]
    values = [
        value
        for row in ws.iter_rows(values_only=True)
        for value in row
        if value is not None
    ]

    assert "Workbook Name" in values
    assert "test.xlsx" in values
    assert "Execution Summary" in values
    assert "WARNING" in values