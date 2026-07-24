"""
id_rules.py
----------------------------------------
Regles de detection de formats ID_NO invalides
Excel Anomaly Detector
"""

from typing import ClassVar, List

import polars as pl

from workbook_intelligence.core.utils.rule_engine import Rule
from workbook_intelligence.core.utils.rule_result import Severity


class InvalidID(Rule):
    """
    Detecte les lignes presentant un format invalide sur la colonne
    ID_NO, si celle-ci est presente dans la feuille.

    Colonne analysee (uniquement si presente) :
    - ID_NO

    Si la colonne ID_NO est absente de la feuille, la regle est
    simplement ignoree, aucune erreur n'est levee.

    Caracteres autorises dans un ID_NO valide :
    - A-Z
    - a-z
    - 0-9
    - -
    - /

    Un identifiant compose uniquement de chiffres, ou uniquement de
    lettres, n'est pas signale : ces caracteres font partie des
    caracteres autorises.

    Les anomalies suivantes sont detectees independamment (une
    valeur peut cumuler plusieurs anomalies) :
    - valeur NULL
    - valeur vide (y compris une valeur composee uniquement
      d'espaces)
    - longueur inferieure a 5
    - longueur superieure a 25
    - presence d'espaces
    - presence de caracteres interdits

    Le resultat inclut une colonne supplementaire _invalid_reason,
    listant pour chaque ligne anormale la ou les raisons detectees
    (ex: "ID_NO: valeur vide, ID_NO: longueur inferieure a 5").

    Les lignes entierement vides (padding de fin de fichier) sont
    exclues au prealable via Rule._exclude_fully_empty_rows() : elles
    ne sont pas de vraies lignes de donnees, donc pas des anomalies
    de format.
    """

    name: ClassVar[str] = "Invalid_ID"
    severity: ClassVar[Severity] = Severity.MEDIUM
    description: ClassVar[str] = (
        "Ligne presentant un format ID_NO invalide sur la colonne "
        "ID_NO presente dans la feuille."
    )
    version: ClassVar[str] = "1.0"

    #: Colonne ID_NO potentielle. Seule sa presence dans la feuille
    #: declenche l'analyse.
    ID_COLUMNS: ClassVar[List[str]] = [
        "ID_NO",
    ]

    #: Cette colonne n'est pas obligatoire : son absence est
    #: ignoree, seule sa presence declenche l'analyse.
    required_columns: ClassVar[List[str]] = []

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        non_empty_rows = self._exclude_fully_empty_rows(df)

        present_columns = [c for c in self.ID_COLUMNS if c in df.columns]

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
                pl.when(col_filled.str.len_chars() < 5)
                .then(pl.lit(f"{c}: longueur inferieure a 5"))
                .otherwise(None)
            )
            reason_exprs.append(
                pl.when(col_filled.str.len_chars() > 25)
                .then(pl.lit(f"{c}: longueur superieure a 25"))
                .otherwise(None)
            )
            reason_exprs.append(
                pl.when(col_filled.str.contains(r"\s"))
                .then(pl.lit(f"{c}: presence d'espaces"))
                .otherwise(None)
            )
            reason_exprs.append(
                pl.when(col_filled.str.contains(r"[^A-Za-z0-9\-/]"))
                .then(pl.lit(f"{c}: caracteres interdits"))
                .otherwise(None)
            )

        invalid_reason_expr = (
            pl.concat_list(reason_exprs).list.drop_nulls().list.join(", ")
        )

        annotated = non_empty_rows.with_columns(
            invalid_reason_expr.alias("_invalid_reason")
        )
        return annotated.filter(pl.col("_invalid_reason") != "")