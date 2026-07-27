"""
test_null_rules.py
----------------------------------------
Tests de la regle Missing_Values
Excel Anomaly Detector
"""

import polars as pl
import pytest

from workbook_intelligence.govern.null_rules import MissingValues
from workbook_intelligence.core.utils.rule_engine import MissingColumnsError
from workbook_intelligence.core.utils.rule_result import Severity


def _make_test_df() -> pl.DataFrame:
    return pl.DataFrame(
        {
            "EXTERNAL_CODE": ["EC001", "", "EC003", ""],
            "DIST_MSISDN": ["77900001", "", "77900003", ""],
            "ID_NO": ["ID001", "", "ID003", ""],
            "USER_CODE": ["UC001", "UC002", "UC003", ""],
            "REFERENCE_ID": ["REF001", "REF002", "REF003", ""],
        }
    )
    # Ligne 0 : complete -> pas d'anomalie.
    # Ligne 1 : EXTERNAL_CODE/DIST_MSISDN/ID_NO vides -> anomalie.
    # Ligne 2 : complete -> pas d'anomalie.
    # Ligne 3 : toutes colonnes vides -> exclue (padding).


def test_detects_missing_values_with_correct_columns_list():
    rule = MissingValues()
    result = rule.execute(_make_test_df(), source_sheet="TestSheet")

    assert result.rule_name == "Missing_Values"
    assert result.severity == Severity.MEDIUM
    assert result.rows_count == 1
    assert (
        result.dataframe["_missing_columns"].to_list()[0]
        == "EXTERNAL_CODE, DIST_MSISDN, ID_NO"
    )
    assert result.include_in_report is False


def test_no_anomaly_when_all_critical_columns_present():
    df = pl.DataFrame(
        {
            "EXTERNAL_CODE": ["EC001", "EC002"],
            "DIST_MSISDN": ["77900001", "77900002"],
            "ID_NO": ["ID001", "ID002"],
            "USER_CODE": ["UC001", "UC002"],
            "REFERENCE_ID": ["REF001", "REF002"],
        }
    )

    rule = MissingValues()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.has_anomalies is False
    assert result.rows_count == 0


def test_fully_empty_row_excluded():
    df = pl.DataFrame(
        {
            "EXTERNAL_CODE": ["EC001", ""],
            "DIST_MSISDN": ["77900001", ""],
            "ID_NO": ["ID001", ""],
            "USER_CODE": ["UC001", ""],
            "REFERENCE_ID": ["REF001", ""],
        }
    )

    rule = MissingValues()
    result = rule.execute(df, source_sheet="TestSheet")

    # La seule ligne "anormale" possible est entierement vide donc
    # exclue : aucune anomalie ne doit remonter.
    assert result.rows_count == 0


def test_missing_required_column_raises():
    df = pl.DataFrame({"EXTERNAL_CODE": ["EC001"]})  # colonnes critiques absentes

    rule = MissingValues()

    with pytest.raises(MissingColumnsError):
        rule.execute(df, source_sheet="TestSheet")
