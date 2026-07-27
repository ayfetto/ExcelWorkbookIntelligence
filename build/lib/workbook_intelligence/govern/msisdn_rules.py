"""
msisdn_rules.py
----------------------------------------
Regles de detection de formats MSISDN invalides
Excel Anomaly Detector
"""

from typing import ClassVar, List

import polars as pl

from workbook_intelligence.core.utils.rule_engine import Rule
from workbook_intelligence.core.utils.rule_result import Severity


class InvalidMSISDN(Rule):
    """
    Detecte les lignes presentant un format invalide sur au moins
    une des colonnes MSISDN presentes dans la feuille.

    Colonnes analysees (uniquement celles presentes) :
    - MSISDN
    - DIST_MSISDN
    - RET_MSISDN

    Une colonne MSISDN absente de la feuille est simplement ignoree,
    aucune erreur n'est levee.

    Pour chaque colonne presente, les anomalies suivantes sont
    detectees independamment (une valeur peut cumuler plusieurs
    anomalies) :
    - valeur vide
    - valeur NULL
    - presence d'espaces
    - presence de lettres
    - presence de caracteres non numeriques
    - longueur inferieure a 10
    - longueur superieure a 15

    Le resultat inclut une colonne supplementaire _invalid_reason,
    listant pour chaque ligne anormale la ou les raisons detectees
    (ex: "DIST_MSISDN: valeur vide, RET_MSISDN: contient des lettres").

    Les lignes entierement vides (padding de fin de fichier) sont
    exclues au prealable via Rule._exclude_fully_empty_rows() : elles
    ne sont pas de vraies lignes de donnees, donc pas des anomalies
    de format.
    """

    name: ClassVar[str] = "Invalid_MSISDN"
    severity: ClassVar[Severity] = Severity.MEDIUM
    description: ClassVar[str] = (
        "Ligne presentant un format MSISDN invalide sur au moins une "
        "colonne MSISDN presente dans la feuille."
    )
    version: ClassVar[str] = "1.0"

    #: Colonnes MSISDN potentielles. Seules celles presentes dans la
    #: feuille analysee sont effectivement controlees.
    MSISDN_COLUMNS: ClassVar[List[str]] = [
        "MSISDN",
        "DIST_MSISDN",
        "RET_MSISDN",
    ]

    #: Aucune de ces colonnes n'est obligatoire : leur absence est
    #: ignoree, seule leur presence declenche l'analyse.
    required_columns: ClassVar[List[str]] = []

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        non_empty_rows = self._exclude_fully_empty_rows(df)

        present_columns = [c for c in self.MSISDN_COLUMNS if c in df.columns]

        if not present_columns:
            return non_empty_rows.filter(pl.lit(False)).with_columns(
                pl.lit("").alias("_invalid_reason")
            )

        reason_exprs = []
        for c in present_columns:
            col = pl.col(c)
            col_filled = col.fill_null("")

            reason_exprs.append(
                pl.when(col.is_null())
                .then(pl.lit(f"{c}: valeur NULL"))
                .otherwise(None)
            )
            reason_exprs.append(
                pl.when(col.is_not_null() & (col_filled.str.strip_chars() == ""))
                .then(pl.lit(f"{c}: valeur vide"))
                .otherwise(None)
            )
            reason_exprs.append(
                pl.when(col_filled.str.contains(r"\s"))
                .then(pl.lit(f"{c}: presence d'espaces"))
                .otherwise(None)
            )
            reason_exprs.append(
                pl.when(col_filled.str.contains(r"[A-Za-z]"))
                .then(pl.lit(f"{c}: presence de lettres"))
                .otherwise(None)
            )
            reason_exprs.append(
                pl.when(col_filled.str.contains(r"[^0-9A-Za-z]"))
                .then(pl.lit(f"{c}: caracteres non numeriques"))
                .otherwise(None)
            )
            reason_exprs.append(
                pl.when(col_filled.str.len_chars() < 10)
                .then(pl.lit(f"{c}: longueur inferieure a 10"))
                .otherwise(None)
            )
            reason_exprs.append(
                pl.when(col_filled.str.len_chars() > 15)
                .then(pl.lit(f"{c}: longueur superieure a 15"))
                .otherwise(None)
            )

        invalid_reason_expr = (
            pl.concat_list(reason_exprs).list.drop_nulls().list.join(", ")
        )

        annotated = non_empty_rows.with_columns(
            invalid_reason_expr.alias("_invalid_reason")
        )
        return annotated.filter(pl.col("_invalid_reason") != "")