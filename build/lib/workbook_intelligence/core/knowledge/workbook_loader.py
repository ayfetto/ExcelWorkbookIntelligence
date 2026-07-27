"""
workbook_loader.py
----------------------------------------
Infrastructure Workbook (chargement)
Excel Anomaly Detector

Ce module ne contient aucune logique metier et ne detecte aucune
anomalie. Il construit uniquement un Workbook logique
(Dict[str, pl.DataFrame]) a partir de l'API existante d'ExcelLoader
et d'ExcelDataSource.

WorkbookLoader ne lit jamais directement de fichier Excel : la
lecture reste l'unique responsabilite d'ExcelLoader, composant
gele. WorkbookLoader ne depend pas de RuleEngine.
"""

from typing import Dict

import polars as pl

from workbook_intelligence.core.utils.data_source import ExcelDataSource
from workbook_intelligence.core.utils.excel_loader import ExcelLoader


class WorkbookLoader:
    """
    Construit un Workbook logique (Dict[str, pl.DataFrame]) a
    partir d'un ExcelLoader deja ouvert, en orchestrant
    get_sheet_names() et ExcelDataSource(loader).get_dataframe(sheet)
    pour chaque feuille.

    Ce Workbook logique est ensuite reutilisable par WorkbookEngine,
    WorkbookProfiler, et les futurs composants (Discovery Engine,
    Knowledge Engine, etc.).
    """

    @staticmethod
    def load(loader: ExcelLoader) -> Dict[str, pl.DataFrame]:
        """
        Retourne un dictionnaire {nom_de_feuille: DataFrame} pour
        toutes les feuilles du classeur charge par loader.
        """
        sheet_names = loader.get_sheet_names()
        data_source = ExcelDataSource(loader)

        return {
            sheet_name: data_source.get_dataframe(sheet_name)
            for sheet_name in sheet_names
        }