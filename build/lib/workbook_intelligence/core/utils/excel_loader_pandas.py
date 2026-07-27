"""
excel_loader.py
----------------------------------------
Module de lecture des fichiers Excel
Excel Anomaly Detector

Responsabilite unique : donner acces aux metadonnees et aux donnees
d'un fichier Excel, en minimisant l'empreinte memoire pour les
fichiers volumineux (>600 Mo).

Deux niveaux d'acces sont proposes :
- Metadonnees (noms de feuilles, dimensions, en-tetes) via openpyxl
  en mode read_only : aucune donnee n'est chargee en memoire.
- Donnees completes (load_sheet) : charge reellement le contenu
  d'une feuille. A n'utiliser que lorsque cela est explicitement
  necessaire (execution du moteur de regles).
"""

from pathlib import Path
from typing import Dict, List

import pandas as pd
import polars as pl
from openpyxl import load_workbook
from openpyxl.workbook.workbook import Workbook


class ExcelLoader:
    """
    Classe responsable du chargement des fichiers Excel.
    """

    def __init__(self, file_path: str) -> None:
        """
        Initialise le loader et ouvre le classeur en mode streaming
        (read_only) pour permettre la lecture des metadonnees sans
        cout memoire significatif.

        Args:
            file_path: Chemin vers le fichier Excel a analyser.

        Raises:
            FileNotFoundError: si le fichier n'existe pas.
        """
        self.file_path = Path(file_path)

        if not self.file_path.exists():
            raise FileNotFoundError(
                f"Fichier introuvable : {self.file_path}"
            )

        # read_only=True : mode streaming d'openpyxl, ne charge pas
        # tout le classeur en memoire.
        # data_only=True : recupere les valeurs calculees des formules
        # plutot que les formules brutes (comportement attendu pour
        # de la detection d'anomalies sur des donnees).
        self._workbook: Workbook = load_workbook(
            filename=self.file_path,
            read_only=True,
            data_only=True,
        )

    # -----------------------------------------

    def get_sheet_names(self) -> List[str]:
        """
        Retourne la liste des feuilles du classeur.

        Ne declenche aucun chargement de donnees.
        """
        return self._workbook.sheetnames

    # -----------------------------------------

    def get_info(self, sheet_name: str) -> Dict:
        """
        Retourne les metadonnees d'une feuille : nombre de lignes,
        nombre de colonnes, noms des colonnes.

        Ne charge que la ligne d'en-tete en memoire ; ne parcourt pas
        les donnees pour obtenir le nombre de lignes (utilise les
        dimensions internes de la feuille).

        Args:
            sheet_name: Nom de la feuille a inspecter.

        Returns:
            Dictionnaire avec les cles "rows", "columns", "column_names".
        """
        sheet = self._workbook[sheet_name]

        rows_iter = sheet.iter_rows(values_only=True)
        header = next(rows_iter, ())
        column_names = [
            str(cell) if cell is not None else "" for cell in header
        ]

        # sheet.max_row inclut la ligne d'en-tete, d'ou le -1.
        # Peut etre legerement surestime sur des fichiers Excel mal
        # formes (cellules vides en fin de feuille) : a surveiller.
        row_count = max(sheet.max_row - 1, 0)

        return {
            "rows": row_count,
            "columns": len(column_names),
            "column_names": column_names,
        }

    # -----------------------------------------

    def get_columns(self, sheet_name: str) -> List[str]:
        """
        Retourne uniquement les noms de colonnes d'une feuille.

        Args:
            sheet_name: Nom de la feuille a inspecter.
        """
        return self.get_info(sheet_name)["column_names"]

    def load_sheet(self, sheet_name: str) -> pl.DataFrame:
        """
        Charge integralement une feuille en DataFrame Polars.

        A n'utiliser que lorsque les donnees completes sont
        necessaires (execution du moteur de regles). Pour de simples
        informations sur la feuille, preferer get_info()/get_columns().

        Note (limitation connue) : cette methode charge encore la
        feuille entiere via pandas avant conversion en Polars.
        """

        print(">>> Avant pandas.read_excel()")

        df = pd.read_excel(
            self.file_path,
            sheet_name=sheet_name,
            dtype=str,
        )

        print(">>> Après pandas.read_excel()")

        df = df.fillna("")

        print(">>> Après fillna()")

        df = pl.from_pandas(df)

        print(">>> Après conversion Polars")

        return df
    # -----------------------------------------

    def close(self) -> None:
        """
        Ferme le classeur openpyxl pour liberer les ressources
        associees au mode streaming.
        """
        self._workbook.close()