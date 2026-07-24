"""
test_valid_records_builder.py
----------------------------------------
Tests de ValidRecordsBuilder
Excel Anomaly Detector
"""

import polars as pl

from workbook_intelligence.govern.duplicate_rules import ExternalCodeMultipleMSISDN
from workbook_intelligence.govern.null_rules import MissingValues
from workbook_intelligence.core.utils.rule_engine import RuleEngine
from workbook_intelligence.core.utils.rule_engine_report import RuleEngineReport
from workbook_intelligence.core.utils.valid_records_builder import ValidRecordsBuilder


def _make_indexed_df() -> pl.DataFrame:
    df = pl.DataFrame(
        {
            "EXTERNAL_CODE": ["EC001", "EC001", "EC002", "EC003", ""],
            "DIST_MSISDN": ["77900001", "77900002", "77900003", "77900004", ""],
            "ID_NO": ["ID001", "ID002", "ID003", "", ""],
            "USER_CODE": ["UC001", "UC002", "UC003", "UC004", ""],
            "REFERENCE_ID": ["REF001", "REF002", "REF003", "REF004", ""],
        }
    )
    return df.with_row_index("_row_id")
    # Ligne 0/1 : EC001 -> ExternalCode_Multiple_MSISDN.
    # Ligne 3 : ID_NO vide -> Missing_Values.
    # Ligne 2 : aucune anomalie -> valide.
    # Ligne 4 : entierement vide -> exclue (ni valide, ni anomalie).


def test_valid_records_excludes_flagged_and_empty_rows():
    indexed_df = _make_indexed_df()

    engine = RuleEngine([ExternalCodeMultipleMSISDN(), MissingValues()])
    report = engine.run(indexed_df, "TestSheet")

    builder = ValidRecordsBuilder()
    valid_df = builder.build(indexed_df, report)

    assert "_row_id" not in valid_df.columns
    assert valid_df["EXTERNAL_CODE"].to_list() == ["EC002"]


def test_valid_records_when_no_rules_executed():
    df = pl.DataFrame({"EXTERNAL_CODE": ["EC001", ""]})
    indexed_df = df.with_row_index("_row_id")

    report = RuleEngineReport(results=[], errors=[])

    builder = ValidRecordsBuilder()
    valid_df = builder.build(indexed_df, report)

    # Seule la ligne vide est exclue ; le reste est considere valide.
    assert valid_df["EXTERNAL_CODE"].to_list() == ["EC001"]


def test_valid_records_row_flagged_by_multiple_rules_excluded_once():
    df = pl.DataFrame(
        {
            "EXTERNAL_CODE": ["EC001", "EC001"],
            "DIST_MSISDN": ["77900001", "77900002"],
            "ID_NO": ["", ""],
            "USER_CODE": ["UC001", "UC002"],
            "REFERENCE_ID": ["REF001", "REF002"],
        }
    )
    indexed_df = df.with_row_index("_row_id")

    engine = RuleEngine([ExternalCodeMultipleMSISDN(), MissingValues()])
    report = engine.run(indexed_df, "TestSheet")

    builder = ValidRecordsBuilder()
    valid_df = builder.build(indexed_df, report)

    # Les 2 lignes sont flagguees par les 2 regles a la fois -> aucune
    # ligne valide, pas de doublon dans le comptage d'exclusion.
    assert valid_df.height == 0
