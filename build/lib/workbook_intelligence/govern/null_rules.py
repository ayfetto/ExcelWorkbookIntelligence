"""
null_rules.py
----------------------------------------
Regles de detection de valeurs manquantes
Excel Anomaly Detector
"""

from pathlib import Path
from typing import ClassVar, List

import polars as pl
import yaml

from workbook_intelligence.core.utils.rule_engine import Rule
from workbook_intelligence.core.utils.rule_result import Severity

#: Emplacement du fichier YAML listant les colonnes identifiantes
#: critiques. Dans l'architecture actuelle, il se trouve sous
#: src/workbook_intelligence/core/config.
_MANDATORY_COLUMNS_PATH = (
    Path(__file__).resolve().parent.parent / "core" / "config" / "mandatory_columns.yaml"
)


def _load_mandatory_columns(path: Path) -> List[str]:
    """
    Charge la liste des colonnes obligatoires depuis un fichier YAML.

    Le fichier doit contenir une cle "mandatory_columns" associee a
    une liste de noms de colonnes, ex:

        mandatory_columns:
          - EXTERNAL_CODE
          - DIST_MSISDN
    """
    with open(path, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    return data["mandatory_columns"]


class MissingValues(Rule):
    """
    Detecte les lignes presentant une valeur manquante sur au moins
    une colonne identifiante critique.

    Les lignes entierement vides (padding de fin de fichier) sont
    exclues au prealable via Rule._exclude_fully_empty_rows() : elles
    ne sont pas de vraies lignes de donnees, donc pas des anomalies
    de valeurs manquantes.

    Le resultat inclut une colonne supplementaire _missing_columns,
    listant pour chaque ligne anormale lesquelles des colonnes
    critiques sont vides (ex: "DIST_MSISDN, ID_NO") - sans elle,
    l'auditeur devrait deviner pourquoi une ligne a ete remontee.
    """

    name: ClassVar[str] = "Missing_Values"
    severity: ClassVar[Severity] = Severity.MEDIUM
    description: ClassVar[str] = (
        "Ligne presentant une valeur manquante sur au moins une "
        "colonne identifiante critique."
    )
    version: ClassVar[str] = "1.0"
    include_in_report: ClassVar[bool] = False

    #: Colonnes identifiantes considerees critiques. Chargees depuis
    #: config/mandatory_columns.yaml (migration depuis une liste
    #: codee en dur) sans modification de l'algorithme de
    #: _analyze() ci-dessous.
    CRITICAL_COLUMNS: ClassVar[List[str]] = _load_mandatory_columns(
        _MANDATORY_COLUMNS_PATH
    )

    required_columns: ClassVar[List[str]] = CRITICAL_COLUMNS

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        non_empty_rows = self._exclude_fully_empty_rows(df)

        missing_columns_expr = (
            pl.concat_list(
                [
                    pl.when(pl.col(c) == "").then(pl.lit(c)).otherwise(None)
                    for c in self.CRITICAL_COLUMNS
                ]
            )
            .list.drop_nulls()
            .list.join(", ")
        )

        annotated = non_empty_rows.with_columns(
            missing_columns_expr.alias("_missing_columns")
        )
        print(
            annotated.select("_missing_columns")
             .group_by("_missing_columns")
             .len()
        )
        return annotated.filter(pl.col("_missing_columns") != "")