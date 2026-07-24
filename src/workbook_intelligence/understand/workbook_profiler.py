"""
workbook_profiler.py
----------------------------------------
Infrastructure Profiler (V1)
Excel Anomaly Detector

Ce module ne contient aucune logique metier et ne detecte aucune
anomalie. Il construit uniquement un profil statistique generique
d'un Workbook (par feuille, puis par colonne) a partir de
DataFrames deja charges.

WorkbookProfiler ne lit jamais de fichier Excel et ne depend ni de
ExcelLoader, ni de RuleEngine, ni de CrossSheetEngine. Il ne
construit aucun index et ne modifie aucun composant existant.
"""

from typing import Any, Dict

import polars as pl


class WorkbookProfiler:
    """
    Construit un profil statistique generique d'un Workbook compose
    d'une ou plusieurs feuilles, deja chargees sous forme de
    DataFrames.

    Pour chaque feuille : nom, nombre de lignes, nombre de colonnes.
    Pour chaque colonne : nom, type Polars, nombre de NULL, nombre
    de chaines vides (apres strip), nombre de valeurs distinctes,
    top 5 des valeurs les plus frequentes.
    Pour les colonnes numeriques : minimum, maximum, moyenne.
    Pour les colonnes Date / Datetime : date minimum, date maximum.
    """

    def __init__(self, sheets: Dict[str, pl.DataFrame]):
        self.sheets = sheets
        self.profile: Dict[str, Any] = {}

    def build_profile(self) -> Dict[str, Any]:
        """
        Construit et retourne le profil complet du Workbook, feuille
        par feuille puis colonne par colonne.
        """
        profile: Dict[str, Any] = {}

        for sheet_name, df in self.sheets.items():
            profile[sheet_name] = {
                "row_count": df.height,
                "column_count": len(df.columns),
                "columns": {
                    column: self._profile_column(df[column])
                    for column in df.columns
                },
            }

        self.profile = profile
        return profile

    @staticmethod
    def _profile_column(series: pl.Series) -> Dict[str, Any]:
        """
        Construit le profil statistique d'une seule colonne.
        """
        dtype = series.dtype
        non_null = series.drop_nulls()

        if dtype == pl.Utf8:
            empty_string_count = non_null.str.strip_chars().eq("").sum()
        else:
            empty_string_count = 0

        top_5_values = []
        if non_null.len() > 0:
            value_counts = non_null.value_counts(sort=True).head(5)
            for row in value_counts.iter_rows(named=True):
                top_5_values.append(
                    {
                        "value": row[series.name],
                        "count": row["count"],
                    }
                )

        column_profile: Dict[str, Any] = {
            "dtype": str(dtype),
            "null_count": series.null_count(),
            "empty_string_count": empty_string_count,
            "distinct_count": non_null.n_unique(),
            "top_5_values": top_5_values,
        }

        if dtype.is_numeric():
            column_profile["min"] = series.min()
            column_profile["max"] = series.max()
            column_profile["mean"] = series.mean()

        if dtype.is_temporal():
            column_profile["min_date"] = series.min()
            column_profile["max_date"] = series.max()

        return column_profile