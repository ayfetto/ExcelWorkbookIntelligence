"""
data_source.py
----------------------------------------
Abstraction de la source de donnees
Excel Anomaly Detector

Objectif : que le futur code d'orchestration (celui qui appellera
RuleEngine.run()) depende d'une abstraction, pas d'une implementation
concrete. ExcelDataSource est l'implementation actuelle ; une
ParquetDataSource ou DuckDBDataSource pourra la remplacer plus tard
sans modifier Rule, RuleEngine, ni les regles metier (rules/), qui ne
manipulent deja que des pl.DataFrame.
"""

from abc import ABC, abstractmethod

import polars as pl

from workbook_intelligence.core.utils.excel_loader import ExcelLoader


class DataSource(ABC):
    """
    Contrat abstrait de fourniture de donnees.

    Toute source de donnees (Excel, CSV, Parquet, DuckDB...) doit
    implementer get_dataframe() et retourner un pl.DataFrame complet
    pour la feuille/table demandee.
    """

    @abstractmethod
    def get_dataframe(
        self, sheet_name: str, columns: list[str] | None = None
    ) -> pl.DataFrame:
        """
        Retourne les donnees de sheet_name.

        Args:
            sheet_name: Nom de la feuille/table a charger.
            columns: Sous-ensemble de colonnes a retourner. Si None,
                retourne toutes les colonnes. Prevu des maintenant
                dans le contrat pour eviter de le modifier plus tard,
                lorsque les sources optimisees (Parquet/DuckDB)
                pourront exploiter ce parametre pour ne lire que ces
                colonnes au niveau du fichier (column pruning), au
                lieu de filtrer apres coup.

        Returns:
            DataFrame Polars, pret a etre transmis a RuleEngine.run().
        """
        raise NotImplementedError


class ExcelDataSource(DataSource):
    """
    Implementation Excel de DataSource, basee sur ExcelLoader.

    Adaptateur fin : ne fait que deleguer a ExcelLoader.load_sheet().
    Ne met rien en cache (voir risque documente dans l'etape de
    conception : appeler get_dataframe() une seule fois par feuille
    cote appelant, pour eviter de relire un fichier >600 Mo plusieurs
    fois).
    """

    def __init__(self, loader: ExcelLoader) -> None:
        """
        Args:
            loader: Instance ExcelLoader deja ouverte sur le fichier
                a analyser.
        """
        self._loader = loader

    def get_dataframe(
        self, sheet_name: str, columns: list[str] | None = None
    ) -> pl.DataFrame:
        df = self._loader.load_sheet(sheet_name)

        # Filtrage post-chargement uniquement : ExcelLoader ne sait pas
        # encore lire selectivement certaines colonnes au niveau du
        # fichier. Aucun gain memoire ici, seulement la conformite au
        # contrat DataSource.
        if columns is not None:
            df = df.select(columns)

        return df