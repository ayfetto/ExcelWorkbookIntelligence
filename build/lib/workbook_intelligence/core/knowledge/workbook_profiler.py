"""
workbook_profiler.py
----------------------------------------
Infrastructure Profiler (V1)
Excel Anomaly Detector

Ce module ne contient aucune logique metier et ne detecte aucune
anomalie. Il construit uniquement un profil statistique generique
d'un Workbook (par feuille, puis par colonne) a partir de
DataFrames deja charges.

WorkbookProfiler repond uniquement a la question "Que contient ce
Workbook ?". Il ne repond jamais a "Les donnees sont-elles bonnes ?"
(audit metier, detection d'anomalies, score, validation) : cette
responsabilite appartient exclusivement a AuditEngine et a ses
profilers specialises (IdentifierProfiler, DateProfiler,
DomainProfiler, RelationshipProfiler). WorkbookProfiler ne les
orchestre jamais.

WorkbookProfiler ne lit jamais de fichier Excel et ne depend ni de
ExcelLoader, ni de RuleEngine, ni de CrossSheetEngine, ni
d'AuditEngine. Il ne construit aucun index et ne modifie aucun
composant existant.
"""

from typing import Any, Dict

import polars as pl


class WorkbookProfiler:
    """
    Construit un profil statistique generique d'un Workbook compose
    d'une ou plusieurs feuilles, deja chargees sous forme de
    DataFrames.

    Pour chaque feuille, le profil contient :
    - summary : row_count, column_count
    - columns : profil de chaque colonne

    Socle commun a toutes les colonnes : dtype, row_count,
    null_count, empty_string_count, distinct_count.
    Colonnes texte : top_5_values.
    Colonnes numeriques : min, max, mean.
    Colonnes Date / Datetime : min_date, max_date.
    """

    def __init__(self, sheets: Dict[str, pl.DataFrame]):
        self.sheets = sheets

    def build_profile(self) -> Dict[str, Any]:
        """
        Construit et retourne le profil complet du Workbook, feuille
        par feuille.
        """
        return {
            sheet_name: self._profile_sheet(df)
            for sheet_name, df in self.sheets.items()
        }

    @staticmethod
    def _profile_sheet(df: pl.DataFrame) -> Dict[str, Any]:
        """
        Construit le profil d'une seule feuille : son resume
        (nombre de lignes, nombre de colonnes) et le profil de
        chacune de ses colonnes.
        """
        return {
            "summary": {
                "row_count": df.height,
                "column_count": len(df.columns),
            },
            "columns": {
                column: WorkbookProfiler._profile_column(df[column])
                for column in df.columns
            },
        }

    @staticmethod
    def _profile_column(series: pl.Series) -> Dict[str, Any]:
        """
        Construit le profil statistique d'une seule colonne :
        socle commun, puis enrichissement selon le type Polars
        (texte, numerique, ou Date / Datetime).
        """
        dtype = series.dtype
        non_null = series.drop_nulls()

        if dtype == pl.Utf8:
            empty_string_count = non_null.str.strip_chars().eq("").sum()
        else:
            empty_string_count = 0

        column_profile: Dict[str, Any] = {
            "dtype": str(dtype),
            "row_count": series.len(),
            "null_count": series.null_count(),
            "empty_string_count": empty_string_count,
            "distinct_count": non_null.n_unique(),
        }

        if dtype == pl.Utf8:
            column_profile.update(WorkbookProfiler._profile_text(non_null))
        elif dtype.is_numeric():
            column_profile.update(WorkbookProfiler._profile_numeric(series))
        elif dtype.is_temporal():
            column_profile.update(WorkbookProfiler._profile_date(series))

        return column_profile

    @staticmethod
    def _profile_numeric(series: pl.Series) -> Dict[str, Any]:
        """
        Statistiques descriptives specifiques aux colonnes
        numeriques : minimum, maximum, moyenne.
        """
        return {
            "min": series.min(),
            "max": series.max(),
            "mean": series.mean(),
        }

    @staticmethod
    def _profile_text(non_null: pl.Series) -> Dict[str, Any]:
        """
        Statistiques descriptives specifiques aux colonnes texte :
        top 5 des valeurs les plus frequentes (calcule sur les
        valeurs non NULL uniquement).
        """
        top_5_values = []

        if non_null.len() > 0:
            value_counts = non_null.value_counts(sort=True).head(5)
            for row in value_counts.iter_rows(named=True):
                top_5_values.append(
                    {
                        "value": row[non_null.name],
                        "count": row["count"],
                    }
                )

        return {"top_5_values": top_5_values}

    @staticmethod
    def _profile_date(series: pl.Series) -> Dict[str, Any]:
        """
        Statistiques descriptives specifiques aux colonnes
        Date / Datetime : date minimum, date maximum.
        """
        return {
            "min_date": series.min(),
            "max_date": series.max(),
        }