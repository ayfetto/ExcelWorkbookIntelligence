"""
duplicate_rules.py
----------------------------------------
Regles de detection de doublons/incoherences croisees
Excel Anomaly Detector
"""

from typing import ClassVar, List

import polars as pl

from workbook_intelligence.core.utils.rule_engine import Rule
from workbook_intelligence.core.utils.rule_result import Severity


class ExternalCodeMultipleMSISDN(Rule):
    """
    Detecte les EXTERNAL_CODE associes a plusieurs MSISDN
    distincts.

    Un EXTERNAL_CODE identifie normalement un seul distributeur/point
    de vente ; s'il apparait avec plusieurs MSISDN differents,
    cela signale une incoherence (doublon d'enregistrement, fraude
    potentielle, ou erreur de saisie).

    Les lignes a EXTERNAL_CODE ou MSISDN vide sont exclues du
    calcul : elles relevent de la regle Missing_Values, pas de
    celle-ci.
    """

    name: ClassVar[str] = "ExternalCode_Multiple_MSISDN"
    severity: ClassVar[Severity] = Severity.CRITICAL
    description: ClassVar[str] = (
        "Un meme EXTERNAL_CODE est associe a plusieurs MSISDN distincts."
    )
    version: ClassVar[str] = "1.0"
    required_columns: ClassVar[List[str]] = ["EXTERNAL_CODE", "DIST_MSISDN"]

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        valid_rows = df.filter(
            (pl.col("EXTERNAL_CODE") != "") & (pl.col("DIST_MSISDN") != "")
        )

        anomalous_codes = (
            valid_rows.group_by("EXTERNAL_CODE")
            .agg(pl.col("DIST_MSISDN").n_unique().alias("_distinct_msisdn_count"))
            .filter(pl.col("_distinct_msisdn_count") > 1)
            .select("EXTERNAL_CODE")
        )

        return valid_rows.join(
            anomalous_codes, on="EXTERNAL_CODE", how="inner"
        ).sort("EXTERNAL_CODE")


class MSISDNMultipleExternalCode(Rule):
    """
    Detecte les MSISDN associes a plusieurs EXTERNAL_CODE
    distincts (symetrique de ExternalCodeMultipleMSISDN).

    Un MSISDN identifie normalement un seul distributeur ; s'il
    apparait avec plusieurs EXTERNAL_CODE differents, cela signale une
    incoherence (meme numero reutilise pour plusieurs comptes).

    Les lignes a EXTERNAL_CODE ou MSISDN vide sont exclues du
    calcul, pour les memes raisons que ExternalCodeMultipleMSISDN.
    """

    name: ClassVar[str] = "MSISDN_Multiple_ExternalCode"
    severity: ClassVar[Severity] = Severity.CRITICAL
    description: ClassVar[str] = (
        "Un meme MSISDN est associe a plusieurs EXTERNAL_CODE distincts."
    )
    version: ClassVar[str] = "1.0"
    required_columns: ClassVar[List[str]] = ["EXTERNAL_CODE", "DIST_MSISDN"]

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        valid_rows = df.filter(
            (pl.col("EXTERNAL_CODE") != "") & (pl.col("DIST_MSISDN") != "")
        )

        anomalous_msisdn = (
            valid_rows.group_by("DIST_MSISDN")
            .agg(pl.col("EXTERNAL_CODE").n_unique().alias("_distinct_code_count"))
            .filter(pl.col("_distinct_code_count") > 1)
            .select("DIST_MSISDN")
        )

        return valid_rows.join(
            anomalous_msisdn, on="DIST_MSISDN", how="inner"
        ).sort("DIST_MSISDN")


class IDNOMultipleMSISDN(Rule):
    """
    Detecte les ID_NO associes a plusieurs MSISDN distincts.

    Un meme numero de piece d'identite ne devrait normalement pas
    etre associe a plusieurs numeros distributeur differents.
    """

    name: ClassVar[str] = "IDNO_Multiple_MSISDN"
    severity: ClassVar[Severity] = Severity.CRITICAL
    description: ClassVar[str] = (
        "Un meme ID_NO est associe a plusieurs MSISDN distincts."
    )
    version: ClassVar[str] = "1.0"
    required_columns: ClassVar[List[str]] = ["ID_NO", "DIST_MSISDN"]

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        valid_rows = df.filter(
            (pl.col("ID_NO") != "") & (pl.col("DIST_MSISDN") != "")
        )

        anomalous_ids = (
            valid_rows.group_by("ID_NO")
            .agg(pl.col("DIST_MSISDN").n_unique().alias("_distinct_msisdn_count"))
            .filter(pl.col("_distinct_msisdn_count") > 1)
            .select("ID_NO")
        )

        return valid_rows.join(
            anomalous_ids, on="ID_NO", how="inner"
        ).sort("ID_NO")


class USERCODEMultipleMSISDN(Rule):
    """
    Detecte les USER_CODE associes a plusieurs MSISDN distincts.

    Distincte de la future regle USER_CODE_Duplicate (doublon simple,
    famille "Duplicate_Rows") : ici, on s'interesse au croisement avec
    MSISDN, pas a la simple repetition de USER_CODE.
    """

    name: ClassVar[str] = "USER_CODE_Multiple_MSISDN"
    severity: ClassVar[Severity] = Severity.CRITICAL
    description: ClassVar[str] = (
        "Un meme USER_CODE est associe a plusieurs MSISDN distincts."
    )
    version: ClassVar[str] = "1.0"
    required_columns: ClassVar[List[str]] = ["USER_CODE", "DIST_MSISDN"]

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        valid_rows = df.filter(
            (pl.col("USER_CODE") != "") & (pl.col("DIST_MSISDN") != "")
        )

        anomalous_codes = (
            valid_rows.group_by("USER_CODE")
            .agg(pl.col("DIST_MSISDN").n_unique().alias("_distinct_msisdn_count"))
            .filter(pl.col("_distinct_msisdn_count") > 1)
            .select("USER_CODE")
        )

        return valid_rows.join(
            anomalous_codes, on="USER_CODE", how="inner"
        ).sort("USER_CODE")


class REFERENCEIDMultipleMSISDN(Rule):
    """
    Detecte les REFERENCE_ID associes a plusieurs MSISDN
    distincts.

    Independante de la future regle REFERENCE_ID_Duplicate (doublon
    simple, famille "Duplicate_Rows").
    """

    name: ClassVar[str] = "REFERENCE_ID_Multiple_MSISDN"
    severity: ClassVar[Severity] = Severity.CRITICAL
    description: ClassVar[str] = (
        "Un meme REFERENCE_ID est associe a plusieurs MSISDN distincts."
    )
    version: ClassVar[str] = "1.0"
    required_columns: ClassVar[List[str]] = ["REFERENCE_ID", "DIST_MSISDN"]

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        valid_rows = df.filter(
            (pl.col("REFERENCE_ID") != "") & (pl.col("DIST_MSISDN") != "")
        )

        anomalous_refs = (
            valid_rows.group_by("REFERENCE_ID")
            .agg(pl.col("DIST_MSISDN").n_unique().alias("_distinct_msisdn_count"))
            .filter(pl.col("_distinct_msisdn_count") > 1)
            .select("REFERENCE_ID")
        )

        return valid_rows.join(
            anomalous_refs, on="REFERENCE_ID", how="inner"
        ).sort("REFERENCE_ID")


class ExactDuplicateRows(Rule):
    """
    Detecte les lignes strictement identiques sur toutes les colonnes.

    Contrairement aux regles precedentes (croisement sur 1-2
    colonnes), cette regle n'a pas de colonnes requises fixes : elle
    s'applique a l'ensemble des colonnes presentes dans le DataFrame
    analyse. required_columns est donc calcule dynamiquement a partir
    de ce DataFrame (voir _validate_columns), plutot que laisse vide,
    pour rester coherent avec le contrat Rule qui expose toujours cet
    attribut.

    Les lignes entierement vides (padding de fin de fichier Excel)
    sont exclues avant la recherche de doublons, via la methode
    partagee Rule._exclude_fully_empty_rows().
    """

    name: ClassVar[str] = "Exact_Duplicate_Rows"
    severity: ClassVar[Severity] = Severity.HIGH
    description: ClassVar[str] = (
        "Lignes strictement identiques sur toutes les colonnes "
        "(doublon exact d'enregistrement)."
    )
    version: ClassVar[str] = "1.0"

    #: Valeur par defaut non utilisee telle quelle : recalculee
    #: dynamiquement dans _validate_columns() a partir du DataFrame
    #: analyse, car cette regle n'a pas de colonnes requises fixes.
    required_columns: ClassVar[List[str]] = []

    def _validate_columns(self, df: pl.DataFrame) -> None:
        """
        Calcule required_columns dynamiquement a partir des colonnes
        du DataFrame analyse, puis delegue a la validation standard
        (qui devient de fait toujours valide, par construction :
        toutes les colonnes de required_columns proviennent de df).
        """
        self.required_columns = list(df.columns)
        super()._validate_columns(df)

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        non_empty_rows = self._exclude_fully_empty_rows(df)

        # Les colonnes techniques (prefixees "_", ex: _row_id ajoute
        # par l'orchestration) ne font jamais partie de la donnee
        # metier et ne doivent jamais influencer la detection de
        # doublons exacts. Sans cette exclusion, un identifiant
        # technique unique par ligne rendrait chaque ligne "unique"
        # par construction et desactiverait silencieusement cette
        # regle.
        business_columns = [
            c for c in non_empty_rows.columns if not c.startswith("_")
        ]

        duplicated_mask = non_empty_rows.select(business_columns).is_duplicated()
        return non_empty_rows.filter(duplicated_mask)


class USERCODEDuplicate(Rule):
    """
    Detecte les USER_CODE qui apparaissent sur plus d'une ligne.

    Doublon simple, independant de toute autre colonne, contrairement
    a USERCODEMultipleMSISDN (qui croise USER_CODE avec MSISDN).
    """

    name: ClassVar[str] = "USER_CODE_Duplicate"
    severity: ClassVar[Severity] = Severity.HIGH
    description: ClassVar[str] = (
        "Un meme USER_CODE apparait sur plusieurs lignes."
    )
    version: ClassVar[str] = "1.0"
    required_columns: ClassVar[List[str]] = ["USER_CODE"]

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        valid_rows = df.filter(pl.col("USER_CODE") != "")

        duplicated_codes = (
            valid_rows.group_by("USER_CODE")
            .agg(pl.len().alias("_row_count"))
            .filter(pl.col("_row_count") > 1)
            .select("USER_CODE")
        )

        return valid_rows.join(
            duplicated_codes, on="USER_CODE", how="inner"
        ).sort("USER_CODE")


class REFERENCEIDDuplicate(Rule):
    """
    Detecte les REFERENCE_ID qui apparaissent sur plus d'une ligne.

    Doublon simple, symetrique de USERCODEDuplicate, independant de
    REFERENCEIDMultipleMSISDN (qui croise avec MSISDN).
    """

    name: ClassVar[str] = "REFERENCE_ID_Duplicate"
    severity: ClassVar[Severity] = Severity.HIGH
    description: ClassVar[str] = (
        "Un meme REFERENCE_ID apparait sur plusieurs lignes."
    )
    version: ClassVar[str] = "1.0"
    required_columns: ClassVar[List[str]] = ["REFERENCE_ID"]

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        valid_rows = df.filter(pl.col("REFERENCE_ID") != "")

        duplicated_refs = (
            valid_rows.group_by("REFERENCE_ID")
            .agg(pl.len().alias("_row_count"))
            .filter(pl.col("_row_count") > 1)
            .select("REFERENCE_ID")
        )

        return valid_rows.join(
            duplicated_refs, on="REFERENCE_ID", how="inner"
        ).sort("REFERENCE_ID")


class IDNOMultipleExternalCode(Rule):
    """
    Detecte les ID_NO associes a plusieurs EXTERNAL_CODE distincts.

    Complete la liste des controles croises identifiants/MSISDN du
    cahier des charges initial (ID_NO x MSISDN etait deja
    couvert par IDNOMultipleMSISDN).
    """

    name: ClassVar[str] = "IDNO_Multiple_ExternalCode"
    severity: ClassVar[Severity] = Severity.CRITICAL
    description: ClassVar[str] = (
        "Un meme ID_NO est associe a plusieurs EXTERNAL_CODE distincts."
    )
    version: ClassVar[str] = "1.0"
    required_columns: ClassVar[List[str]] = ["ID_NO", "EXTERNAL_CODE"]

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        valid_rows = df.filter(
            (pl.col("ID_NO") != "") & (pl.col("EXTERNAL_CODE") != "")
        )

        anomalous_ids = (
            valid_rows.group_by("ID_NO")
            .agg(pl.col("EXTERNAL_CODE").n_unique().alias("_distinct_code_count"))
            .filter(pl.col("_distinct_code_count") > 1)
            .select("ID_NO")
        )

        return valid_rows.join(
            anomalous_ids, on="ID_NO", how="inner"
        ).sort("ID_NO")