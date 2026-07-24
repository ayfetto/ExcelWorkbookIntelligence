"""
cross_sheet_engine.py
----------------------------------------
Infrastructure Cross-Sheet (V1)
Excel Anomaly Detector

Ce module ne contient aucune logique metier et ne detecte aucune
anomalie. Il prepare uniquement les index de comparaison qui seront
utilises par les futures Cross-Sheet Rules.

Ce package est totalement independant des Business Rules et des
Single Sheet Rules, et ne modifie aucun composant existant
(Rule, RuleEngine, RuleResult, RuleEngineReport, ReportGenerator,
Registry).
"""

from typing import Dict, Set

import polars as pl


class CrossSheetEngine:
    """
    Prepare les index de comparaison entre deux feuilles
    (sheet0_df et sheet1_df) sur un ensemble de colonnes cles.

    Le moteur ne compare rien et ne produit aucun resultat : il se
    contente de conserver les DataFrames fournis et de construire,
    pour chaque colonne cle, un index associant chaque valeur
    metier a l'ensemble des numeros de lignes ou elle apparait.
    """

    #: Colonnes cles pour lesquelles un index est prepare.
    KEY_COLUMNS = [
        "MSISDN",
        "USER_CODE",
        "EXTERNAL_CODE",
        "ID_NO",
        "REFERENCE_ID",
    ]

    def __init__(self, sheet0_df: pl.DataFrame, sheet1_df: pl.DataFrame):
        self.sheet0_df = sheet0_df
        self.sheet1_df = sheet1_df

        self.sheet0_indexes: Dict[str, Dict[str, Set[int]]] = {}
        self.sheet1_indexes: Dict[str, Dict[str, Set[int]]] = {}

    def prepare_indexes(self) -> None:
        """
        Construit les index de comparaison pour Sheet0 et Sheet1,
        pour chacune des colonnes cles presentes dans la feuille
        correspondante.
        """
        for column in self.KEY_COLUMNS:
            if column in self.sheet0_df.columns:
                self.sheet0_indexes[column] = self._build_index(
                    self.sheet0_df, column
                )

            if column in self.sheet1_df.columns:
                self.sheet1_indexes[column] = self._build_index(
                    self.sheet1_df, column
                )

    @staticmethod
    def _build_index(df: pl.DataFrame, column: str) -> Dict[str, Set[int]]:
        """
        Construit un index {valeur: {numeros de lignes}} pour une
        colonne donnee d'un DataFrame. Les valeurs NULL ne sont pas
        indexees.
        """
        index: Dict[str, Set[int]] = {}

        for row_number, value in enumerate(df[column]):
            if value is None:
                continue
            index.setdefault(value, set()).add(row_number)

        return index