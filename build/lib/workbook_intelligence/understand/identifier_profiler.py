"""
identifier_profiler.py
----------------------------------------
Infrastructure Audit (profil des colonnes identifiantes)
Excel Anomaly Detector

Ce module ne contient aucune logique metier et ne detecte aucune
anomalie. Il construit uniquement un profil d'audit des colonnes
identifiantes d'un Workbook (Dict[str, pl.DataFrame]) : nombre de
NULL, nombre de valeurs vides, nombre de valeurs distinctes, nombre
de doublons, taux d'unicite et taux de completude.

IdentifierProfiler ne modifie aucun DataFrame, ne depend d'aucun
composant existant (Rule, RuleEngine, WorkbookEngine,
WorkbookProfiler, etc.) et fonctionne avec un nombre arbitraire de
feuilles.
"""

from typing import Any, Dict

import polars as pl


class IdentifierProfiler:
    """
    Construit le profil d'audit des colonnes identifiantes presentes
    dans un Workbook, feuille par feuille.

    Colonnes identifiantes profilees (uniquement si presentes) :
    - MSISDN
    - USER_CODE
    - EXTERNAL_CODE
    - ID_NO
    - REFERENCE_ID

    Une colonne absente d'une feuille est simplement ignoree pour
    cette feuille.

    Pour chaque colonne presente, le profil contient :
    - null_count : nombre de valeurs NULL
    - empty_count : nombre de valeurs vides (chaine vide ou
      composee uniquement d'espaces, apres strip)
    - distinct_count : nombre de valeurs distinctes parmi les
      valeurs valides (non NULL, non vides)
    - duplicate_count : nombre de valeurs valides excedentaires par
      rapport aux valeurs distinctes (valid_count - distinct_count)
    - uniqueness_percent : pourcentage de valeurs distinctes parmi
      les valeurs valides
    - completeness_percent : pourcentage de valeurs valides parmi
      l'ensemble des lignes de la feuille
    """

    #: Colonnes identifiantes a profiler, si presentes.
    IDENTIFIER_COLUMNS = [
        "MSISDN",
        "USER_CODE",
        "EXTERNAL_CODE",
        "ID_NO",
        "REFERENCE_ID",
    ]

    def __init__(self, sheets: Dict[str, pl.DataFrame]):
        self.sheets = sheets
        self.profile: Dict[str, Any] = {}

    def build_profile(self) -> Dict[str, Any]:
        """
        Construit et retourne le profil d'audit des colonnes
        identifiantes, feuille par feuille.
        """
        profile: Dict[str, Any] = {}

        for sheet_name, df in self.sheets.items():
            sheet_profile: Dict[str, Any] = {}

            for column in self.IDENTIFIER_COLUMNS:
                if column in df.columns:
                    sheet_profile[column] = self._profile_column(df[column])

            profile[sheet_name] = sheet_profile

        self.profile = profile
        return profile

    @staticmethod
    def _profile_column(series: pl.Series) -> Dict[str, Any]:
        """
        Construit le profil d'audit d'une seule colonne
        identifiante.
        """
        total_rows = series.len()
        null_count = series.null_count()

        non_null = series.drop_nulls()

        if series.dtype == pl.Utf8:
            is_empty = non_null.str.strip_chars() == ""
            empty_count = is_empty.sum()
            valid_series = non_null.filter(~is_empty)
        else:
            empty_count = 0
            valid_series = non_null

        valid_count = valid_series.len()
        distinct_count = valid_series.n_unique()
        duplicate_count = valid_count - distinct_count

        uniqueness_percent = (
            (distinct_count / valid_count) * 100 if valid_count > 0 else 0.0
        )
        completeness_percent = (
            (valid_count / total_rows) * 100 if total_rows > 0 else 0.0
        )

        return {
            "null_count": null_count,
            "empty_count": empty_count,
            "distinct_count": distinct_count,
            "duplicate_count": duplicate_count,
            "uniqueness_percent": uniqueness_percent,
            "completeness_percent": completeness_percent,
        }