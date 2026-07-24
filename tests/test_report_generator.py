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