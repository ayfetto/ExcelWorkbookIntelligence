"""
test_duplicate_rules.py
----------------------------------------
Tests de la regle ExternalCode_Multiple_MSISDN
Excel Anomaly Detector
"""

import polars as pl
import pytest

from workbook_intelligence.govern.duplicate_rules import (
    ExactDuplicateRows,
    ExternalCodeMultipleMSISDN,
    IDNOMultipleExternalCode,
    IDNOMultipleMSISDN,
    MSISDNMultipleExternalCode,
    REFERENCEIDDuplicate,
    REFERENCEIDMultipleMSISDN,
    USERCODEDuplicate,
    USERCODEMultipleMSISDN,
)
from workbook_intelligence.core.utils.rule_engine import MissingColumnsError
from workbook_intelligence.core.utils.rule_result import Severity


def _make_test_df() -> pl.DataFrame:
    """
    Jeu de donnees dedie couvrant les cas :
    - EC001 : 2 DIST_MSISDN distincts -> anomalie (2 lignes)
    - EC002 : meme DIST_MSISDN repete -> pas d'anomalie
    - EXTERNAL_CODE vide -> exclu du calcul
    - DIST_MSISDN vide -> exclu du calcul
    - EC004 : ligne isolee, aucune anomalie
    """
    return pl.DataFrame(
        {
            "EXTERNAL_CODE": ["EC001", "EC001", "EC002", "EC002", "", "EC003", "EC004"],
            "DIST_MSISDN": [
                "77900001",
                "77900002",
                "77900003",
                "77900003",
                "77900004",
                "",
                "77900005",
            ],
        }
    )


def test_detects_external_code_with_multiple_msisdn():
    rule = ExternalCodeMultipleMSISDN()
    result = rule.execute(_make_test_df(), source_sheet="TestSheet")

    assert result.rule_name == "ExternalCode_Multiple_MSISDN"
    assert result.severity == Severity.CRITICAL
    assert result.has_anomalies is True
    assert result.rows_count == 2
    assert set(result.dataframe["EXTERNAL_CODE"].to_list()) == {"EC001"}
    assert set(result.dataframe["DIST_MSISDN"].to_list()) == {
        "77900001",
        "77900002",
    }


def test_no_anomaly_when_msisdn_repeated_or_excluded():
    # Uniquement EC002 (msisdn repete), EXTERNAL_CODE vide, DIST_MSISDN vide
    df = pl.DataFrame(
        {
            "EXTERNAL_CODE": ["EC002", "EC002", ""],
            "DIST_MSISDN": ["77900003", "77900003", "77900004"],
        }
    )

    rule = ExternalCodeMultipleMSISDN()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.has_anomalies is False
    assert result.rows_count == 0


def test_missing_required_column_raises():
    df = pl.DataFrame({"EXTERNAL_CODE": ["EC001"]})  # DIST_MSISDN absente

    rule = ExternalCodeMultipleMSISDN()

    with pytest.raises(MissingColumnsError):
        rule.execute(df, source_sheet="TestSheet")


def _make_msisdn_test_df() -> pl.DataFrame:
    """
    - 77900001 : associe a 2 EXTERNAL_CODE distincts -> anomalie
    - 77900002 : associe au meme EXTERNAL_CODE repete -> pas d'anomalie
    """
    return pl.DataFrame(
        {
            "DIST_MSISDN": ["77900001", "77900001", "77900002", "77900002", ""],
            "EXTERNAL_CODE": ["EC001", "EC002", "EC003", "EC003", "EC004"],
        }
    )


def test_detects_msisdn_with_multiple_external_code():
    rule = MSISDNMultipleExternalCode()
    result = rule.execute(_make_msisdn_test_df(), source_sheet="TestSheet")

    assert result.rule_name == "MSISDN_Multiple_ExternalCode"
    assert result.rows_count == 2
    assert set(result.dataframe["DIST_MSISDN"].to_list()) == {"77900001"}
    assert set(result.dataframe["EXTERNAL_CODE"].to_list()) == {"EC001", "EC002"}


def test_no_anomaly_when_external_code_repeated():
    df = pl.DataFrame(
        {
            "DIST_MSISDN": ["77900002", "77900002"],
            "EXTERNAL_CODE": ["EC003", "EC003"],
        }
    )

    rule = MSISDNMultipleExternalCode()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.has_anomalies is False
    assert result.rows_count == 0


def test_detects_idno_with_multiple_msisdn():
    df = pl.DataFrame(
        {
            "ID_NO": ["ID001", "ID001", "ID002", "ID002"],
            "DIST_MSISDN": ["77900001", "77900002", "77900003", "77900003"],
        }
    )

    rule = IDNOMultipleMSISDN()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.rule_name == "IDNO_Multiple_MSISDN"
    assert result.rows_count == 2
    assert set(result.dataframe["ID_NO"].to_list()) == {"ID001"}


def test_detects_usercode_with_multiple_msisdn():
    df = pl.DataFrame(
        {
            "USER_CODE": ["UC001", "UC001", "UC002", "UC002", "", "UC003"],
            "DIST_MSISDN": ["77900001", "77900002", "77900003", "77900003", "77900004", ""],
        }
    )

    rule = USERCODEMultipleMSISDN()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.rule_name == "USER_CODE_Multiple_MSISDN"
    assert result.rows_count == 2
    assert set(result.dataframe["USER_CODE"].to_list()) == {"UC001"}


def test_no_anomaly_when_msisdn_repeated_for_usercode():
    df = pl.DataFrame(
        {
            "USER_CODE": ["UC002", "UC002"],
            "DIST_MSISDN": ["77900003", "77900003"],
        }
    )

    rule = USERCODEMultipleMSISDN()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.has_anomalies is False
    assert result.rows_count == 0


def test_usercode_rule_missing_column_raises():
    df = pl.DataFrame({"USER_CODE": ["UC001"]})  # DIST_MSISDN absente

    rule = USERCODEMultipleMSISDN()

    with pytest.raises(MissingColumnsError):
        rule.execute(df, source_sheet="TestSheet")


def test_detects_reference_id_with_multiple_msisdn():
    df = pl.DataFrame(
        {
            "REFERENCE_ID": ["REF001", "REF001", "REF002", "REF002", "", "REF003"],
            "DIST_MSISDN": ["77900001", "77900002", "77900003", "77900003", "77900004", ""],
        }
    )

    rule = REFERENCEIDMultipleMSISDN()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.rule_name == "REFERENCE_ID_Multiple_MSISDN"
    assert result.rows_count == 2
    assert set(result.dataframe["REFERENCE_ID"].to_list()) == {"REF001"}


def test_no_anomaly_when_msisdn_repeated_for_reference_id():
    df = pl.DataFrame(
        {
            "REFERENCE_ID": ["REF002", "REF002"],
            "DIST_MSISDN": ["77900003", "77900003"],
        }
    )

    rule = REFERENCEIDMultipleMSISDN()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.has_anomalies is False
    assert result.rows_count == 0


def test_reference_id_rule_missing_column_raises():
    df = pl.DataFrame({"REFERENCE_ID": ["REF001"]})  # DIST_MSISDN absente

    rule = REFERENCEIDMultipleMSISDN()

    with pytest.raises(MissingColumnsError):
        rule.execute(df, source_sheet="TestSheet")


def test_detects_exact_duplicate_rows():
    df = pl.DataFrame(
        {
            "A": ["X", "X", "X", "", ""],
            "B": ["Y", "Y", "Y2", "", ""],
            "C": ["Z", "Z", "Z", "", ""],
        }
    )
    # Lignes 0 et 1 : doublon exact (X,Y,Z). Ligne 2 : differe sur B.
    # Lignes 3 et 4 : entierement vides, doivent etre exclues (et ne
    # pas se compter comme doublons entre elles).

    rule = ExactDuplicateRows()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.rule_name == "Exact_Duplicate_Rows"
    assert result.severity == Severity.HIGH
    assert result.rows_count == 2
    assert result.dataframe["B"].to_list() == ["Y", "Y"]


def test_no_duplicate_when_rows_differ():
    df = pl.DataFrame(
        {
            "A": ["X", "X2"],
            "B": ["Y", "Y"],
        }
    )

    rule = ExactDuplicateRows()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.has_anomalies is False
    assert result.rows_count == 0


def test_required_columns_computed_dynamically():
    df = pl.DataFrame({"A": ["X"], "B": ["Y"]})

    rule = ExactDuplicateRows()
    rule.execute(df, source_sheet="TestSheet")

    assert rule.required_columns == ["A", "B"]


def test_detects_usercode_duplicate():
    df = pl.DataFrame(
        {
            "USER_CODE": ["UC001", "UC001", "UC002", ""],
        }
    )

    rule = USERCODEDuplicate()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.rule_name == "USER_CODE_Duplicate"
    assert result.severity == Severity.HIGH
    assert result.rows_count == 2
    assert result.dataframe["USER_CODE"].to_list() == ["UC001", "UC001"]


def test_no_duplicate_when_usercode_unique():
    df = pl.DataFrame({"USER_CODE": ["UC001", "UC002", "UC003"]})

    rule = USERCODEDuplicate()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.has_anomalies is False
    assert result.rows_count == 0


def test_usercode_duplicate_rule_missing_column_raises():
    df = pl.DataFrame({"OTHER_COLUMN": ["X"]})

    rule = USERCODEDuplicate()

    with pytest.raises(MissingColumnsError):
        rule.execute(df, source_sheet="TestSheet")


def test_detects_reference_id_duplicate():
    df = pl.DataFrame(
        {
            "REFERENCE_ID": ["REF001", "REF001", "REF002", ""],
        }
    )

    rule = REFERENCEIDDuplicate()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.rule_name == "REFERENCE_ID_Duplicate"
    assert result.severity == Severity.HIGH
    assert result.rows_count == 2
    assert result.dataframe["REFERENCE_ID"].to_list() == ["REF001", "REF001"]


def test_no_duplicate_when_reference_id_unique():
    df = pl.DataFrame({"REFERENCE_ID": ["REF001", "REF002", "REF003"]})

    rule = REFERENCEIDDuplicate()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.has_anomalies is False
    assert result.rows_count == 0


def test_reference_id_duplicate_rule_missing_column_raises():
    df = pl.DataFrame({"OTHER_COLUMN": ["X"]})

    rule = REFERENCEIDDuplicate()

    with pytest.raises(MissingColumnsError):
        rule.execute(df, source_sheet="TestSheet")


def test_detects_idno_with_multiple_external_code():
    df = pl.DataFrame(
        {
            "ID_NO": ["ID001", "ID001", "ID002", "ID002", "", "ID003"],
            "EXTERNAL_CODE": ["EC001", "EC002", "EC003", "EC003", "EC004", ""],
        }
    )

    rule = IDNOMultipleExternalCode()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.rule_name == "IDNO_Multiple_ExternalCode"
    assert result.rows_count == 2
    assert set(result.dataframe["ID_NO"].to_list()) == {"ID001"}


def test_no_anomaly_when_external_code_repeated_for_idno():
    df = pl.DataFrame(
        {
            "ID_NO": ["ID002", "ID002"],
            "EXTERNAL_CODE": ["EC003", "EC003"],
        }
    )

    rule = IDNOMultipleExternalCode()
    result = rule.execute(df, source_sheet="TestSheet")

    assert result.has_anomalies is False
    assert result.rows_count == 0


def test_idno_external_code_rule_missing_column_raises():
    df = pl.DataFrame({"ID_NO": ["ID001"]})  # EXTERNAL_CODE absente

    rule = IDNOMultipleExternalCode()

    with pytest.raises(MissingColumnsError):
        rule.execute(df, source_sheet="TestSheet")


def test_exact_duplicate_rows_ignores_technical_columns():
    df = pl.DataFrame(
        {
            "A": ["X", "X", "X2"],
            "B": ["Y", "Y", "Y"],
        }
    )
    # Ajout d'une colonne technique unique par ligne (simule _row_id) :
    # ne doit PAS empecher la detection du doublon sur A/B.
    indexed_df = df.with_row_index("_row_id")

    rule = ExactDuplicateRows()
    result = rule.execute(indexed_df, source_sheet="TestSheet")

    assert result.rows_count == 2
    assert result.dataframe["A"].to_list() == ["X", "X"]