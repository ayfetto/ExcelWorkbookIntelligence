"""
workbook_engine.py
----------------------------------------
Infrastructure Workbook (metadonnees)
Excel Anomaly Detector

Ce module ne contient aucune logique metier et ne detecte aucune
anomalie. Il construit uniquement les metadonnees decrivant un
Workbook logique (feuilles, lignes, colonnes, colonnes communes et
specifiques) a partir de DataFrames deja charges.

WorkbookEngine ne lit jamais de fichier Excel : le chargement reste
l'unique responsabilite d'ExcelLoader. WorkbookEngine recoit un
Dict[str, pl.DataFrame] deja charge.

Ce module ne modifie aucun composant existant (Rule, RuleEngine,
RuleResult, RuleEngineReport, ReportGenerator, Registry, ExcelLoader,
ExcelDataSource) et ne construit aucun index de comparaison.
"""

from typing import Any, Dict, List

import polars as pl


class WorkbookEngine:
    """
    Construit les metadonnees d'un Workbook logique compose d'une ou
    plusieurs feuilles, deja chargees sous forme de DataFrames.

    Le moteur fonctionne avec un nombre arbitraire de feuilles (1,
    2, 10, 20...) sans jamais supposer l'existence d'un nom de
    feuille particulier.
    """

    def __init__(self, sheets: Dict[str, pl.DataFrame]):
        self.sheets = sheets
        self.metadata: Dict[str, Any] = {}

    def build_metadata(self) -> Dict[str, Any]:
        """
        Construit et retourne les metadonnees du Workbook :
        - sheet_names : liste des noms de feuilles
        - sheet_row_counts : nombre de lignes par feuille
        - total_rows : nombre total de lignes, toutes feuilles confondues
        - sheet_columns : liste des colonnes par feuille
        - common_columns : colonnes presentes dans toutes les feuilles
        - specific_columns : colonnes propres a chaque feuille
          (presentes dans cette feuille mais pas dans toutes les autres)
        """
        sheet_names = list(self.sheets.keys())

        sheet_row_counts = {
            sheet_name: df.height for sheet_name, df in self.sheets.items()
        }
        total_rows = sum(sheet_row_counts.values())

        sheet_columns = {
            sheet_name: list(df.columns) for sheet_name, df in self.sheets.items()
        }

        common_columns = self._compute_common_columns(sheet_columns)

        specific_columns = {
            sheet_name: [
                column for column in columns if column not in common_columns
            ]
            for sheet_name, columns in sheet_columns.items()
        }

        self.metadata = {
            "sheet_names": sheet_names,
            "sheet_row_counts": sheet_row_counts,
            "total_rows": total_rows,
            "sheet_columns": sheet_columns,
            "common_columns": common_columns,
            "specific_columns": specific_columns,
        }

        return self.metadata

    @staticmethod
    def _compute_common_columns(
        sheet_columns: Dict[str, List[str]]
    ) -> List[str]:
        """
        Calcule les colonnes presentes dans toutes les feuilles,
        en conservant l'ordre d'apparition de la premiere feuille.
        """
        if not sheet_columns:
            return []

        columns_per_sheet = list(sheet_columns.values())
        common_set = set(columns_per_sheet[0])
        for columns in columns_per_sheet[1:]:
            common_set &= set(columns)

        first_sheet_columns = columns_per_sheet[0]
        return [column for column in first_sheet_columns if column in common_set]