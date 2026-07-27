"""
relationship_profiler.py
----------------------------------------
Infrastructure Audit (profil des relations entre colonnes
identifiantes)
Excel Anomaly Detector

Ce module ne contient aucune logique metier et ne detecte aucune
anomalie. Il construit uniquement un profil de cardinalite des
relations entre colonnes identifiantes d'un Workbook
(Dict[str, pl.DataFrame]) : nombre de paires distinctes, et
repartition de ces paires en one-to-one, one-to-many, many-to-one
et many-to-many.

RelationshipProfiler ne modifie aucun DataFrame, ne depend d'aucun
composant existant (Rule, RuleEngine, WorkbookEngine,
WorkbookProfiler, IdentifierProfiler, DateProfiler, DomainProfiler,
etc.) et fonctionne avec un nombre arbitraire de feuilles.
"""

from typing import Any, Dict, List, Tuple

import polars as pl


class RelationshipProfiler:
    """
    Construit le profil de cardinalite des relations entre colonnes
    identifiantes presentes dans un Workbook, feuille par feuille.

    Relations profilees (uniquement si les deux colonnes sont
    presentes) :
    - MSISDN <-> USER_CODE
    - MSISDN <-> EXTERNAL_CODE
    - MSISDN <-> ID_NO
    - USER_CODE <-> EXTERNAL_CODE
    - USER_CODE <-> ID_NO
    - EXTERNAL_CODE <-> ID_NO
    - REFERENCE_ID <-> MSISDN

    Une relation dont une des deux colonnes est absente d'une
    feuille est simplement ignoree pour cette feuille.

    Pour chaque relation profilee, le resultat contient :
    - left_column
    - right_column
    - distinct_pairs : nombre de paires (valeur gauche, valeur
      droite) distinctes, calculees sur les lignes ou les deux
      valeurs sont valides (non NULL, non vides)
    - one_to_one_count : paires ou la valeur gauche n'est associee
      qu'a cette seule valeur droite, et reciproquement
    - one_to_many_count : paires ou la valeur gauche est associee a
      plusieurs valeurs droites, mais la valeur droite n'est
      associee qu'a cette seule valeur gauche
    - many_to_one_count : paires ou la valeur gauche n'est associee
      qu'a cette seule valeur droite, mais la valeur droite est
      associee a plusieurs valeurs gauches
    - many_to_many_count : paires ou la valeur gauche et la valeur
      droite sont chacune associees a plusieurs valeurs
    """

    #: Relations a profiler, si les deux colonnes sont presentes.
    RELATIONSHIPS: List[Tuple[str, str]] = [
        ("MSISDN", "USER_CODE"),
        ("MSISDN", "EXTERNAL_CODE"),
        ("MSISDN", "ID_NO"),
        ("USER_CODE", "EXTERNAL_CODE"),
        ("USER_CODE", "ID_NO"),
        ("EXTERNAL_CODE", "ID_NO"),
        ("REFERENCE_ID", "MSISDN"),
    ]

    def __init__(self, sheets: Dict[str, pl.DataFrame]):
        self.sheets = sheets
        self.profile: Dict[str, Any] = {}

    def build_profile(self) -> Dict[str, Any]:
        """
        Construit et retourne le profil des relations entre
        colonnes identifiantes, feuille par feuille.
        """
        profile: Dict[str, Any] = {}

        for sheet_name, df in self.sheets.items():
            sheet_profile: Dict[str, Any] = {}

            for left_column, right_column in self.RELATIONSHIPS:
                if left_column in df.columns and right_column in df.columns:
                    relation_key = f"{left_column}__{right_column}"
                    sheet_profile[relation_key] = self._profile_relationship(
                        df, left_column, right_column
                    )

            profile[sheet_name] = sheet_profile

        self.profile = profile
        return profile

    @staticmethod
    def _profile_relationship(
        df: pl.DataFrame, left_column: str, right_column: str
    ) -> Dict[str, Any]:
        """
        Construit le profil de cardinalite d'une seule relation
        entre deux colonnes.
        """
        left_series = df[left_column]
        right_series = df[right_column]

        valid_mask = left_series.is_not_null() & right_series.is_not_null()

        if left_series.dtype == pl.Utf8:
            valid_mask = valid_mask & (left_series.str.strip_chars() != "")
        if right_series.dtype == pl.Utf8:
            valid_mask = valid_mask & (right_series.str.strip_chars() != "")

        distinct_pairs_df = (
            df.filter(valid_mask).select([left_column, right_column]).unique()
        )

        pairs = list(
            zip(
                distinct_pairs_df[left_column].to_list(),
                distinct_pairs_df[right_column].to_list(),
            )
        )

        right_values_per_left: Dict[Any, set] = {}
        left_values_per_right: Dict[Any, set] = {}

        for left_value, right_value in pairs:
            right_values_per_left.setdefault(left_value, set()).add(right_value)
            left_values_per_right.setdefault(right_value, set()).add(left_value)

        one_to_one_count = 0
        one_to_many_count = 0
        many_to_one_count = 0
        many_to_many_count = 0

        for left_value, right_value in pairs:
            left_is_single = len(right_values_per_left[left_value]) == 1
            right_is_single = len(left_values_per_right[right_value]) == 1

            if left_is_single and right_is_single:
                one_to_one_count += 1
            elif left_is_single and not right_is_single:
                many_to_one_count += 1
            elif not left_is_single and right_is_single:
                one_to_many_count += 1
            else:
                many_to_many_count += 1

        return {
            "left_column": left_column,
            "right_column": right_column,
            "distinct_pairs": len(pairs),
            "one_to_one_count": one_to_one_count,
            "one_to_many_count": one_to_many_count,
            "many_to_one_count": many_to_one_count,
            "many_to_many_count": many_to_many_count,
        }