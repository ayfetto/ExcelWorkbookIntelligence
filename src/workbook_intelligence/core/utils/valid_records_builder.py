"""
valid_records_builder.py
----------------------------------------
Calcul des lignes valides (sans anomalie)
Excel Anomaly Detector

Composant metier independant : ne fait partie ni de RuleEngine (qui
execute uniquement les regles), ni de ReportGenerator (qui genere
uniquement le rapport). Recoit un DataFrame source deja indexe par
l'orchestration (colonne technique "_row_id") et le RuleEngineReport
deja calcule, et retourne les lignes ne correspondant a aucune
anomalie detectee.

Ne depend jamais du contenu ni des colonnes ajoutees par les regles
(ex: _missing_columns) : seule la colonne technique d'identification
(_row_id) est utilisee pour la correlation, ce qui evite tout
couplage implicite avec le comportement interne des regles.
"""

from typing import Any

import polars as pl

from workbook_intelligence.core.utils.rule_engine_report import RuleEngineReport

DEFAULT_ROW_ID_COLUMN = "_row_id"


class ValidRecordsBuilder:
    """
    Calcule les enregistrements valides (aucune anomalie detectee)
    a partir d'un DataFrame indexe et d'un RuleEngineReport.
    """

    def build(
        self,
        indexed_df: pl.DataFrame,
        report: RuleEngineReport,
        row_id_column: str = DEFAULT_ROW_ID_COLUMN,
    ) -> pl.DataFrame:
        """
        Args:
            indexed_df: DataFrame source, deja indexe par
                l'orchestration (doit contenir row_id_column).
            report: RuleEngineReport deja calcule par RuleEngine.run()
                sur ce meme indexed_df.
            row_id_column: Nom de la colonne technique d'identifiant
                de ligne.

        Returns:
            DataFrame Polars des lignes valides, colonnes metier
            uniquement (row_id_column retiree).
        """
        anomalous_ids = self._collect_anomalous_ids(report, row_id_column)

        business_columns = self._business_columns(indexed_df, row_id_column)
        non_empty_mask = self._non_empty_mask(indexed_df, business_columns)

        valid_records = indexed_df.filter(non_empty_mask)

        if anomalous_ids:
            valid_records = valid_records.filter(
                ~pl.col(row_id_column).is_in(anomalous_ids)
            )

        return valid_records.drop(row_id_column)

    # -----------------------------------------

    def _collect_anomalous_ids(
        self, report: RuleEngineReport, row_id_column: str
    ) -> list[Any]:
        """
        Rassemble l'ensemble des identifiants de ligne apparaissant
        dans au moins un RuleResult, tous confondus.
        """
        anomalous_ids: set[Any] = set()

        for result in report.results:
            if row_id_column in result.dataframe.columns:
                anomalous_ids.update(result.dataframe[row_id_column].to_list())

        return list(anomalous_ids)

    # -----------------------------------------

    def _business_columns(
        self, df: pl.DataFrame, row_id_column: str
    ) -> list[str]:
        """
        Colonnes metier du DataFrame : toutes sauf les colonnes
        techniques (prefixees "_"), dont row_id_column.
        """
        return [c for c in df.columns if not c.startswith("_")]

    # -----------------------------------------

    def _non_empty_mask(
        self, df: pl.DataFrame, business_columns: list[str]
    ) -> pl.Expr:
        """
        Masque excluant les lignes entierement vides (padding de fin
        de fichier Excel) sur les colonnes metier uniquement.
        """
        if not business_columns:
            return pl.lit(True)

        return pl.any_horizontal([pl.col(c) != "" for c in business_columns])
