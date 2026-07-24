"""
business_rules.py
----------------------------------------
Regles de cohérence metier (Business Rules)
Excel Anomaly Detector
"""

from typing import ClassVar, List

import polars as pl

from workbook_intelligence.core.utils.rule_engine import Rule
from workbook_intelligence.core.utils.rule_result import Severity


class ActiveUserMissingKYC(Rule):
    """
    Detecte les lignes presentant un compte actif dont le dossier
    KYC minimum est incomplet.

    Colonnes analysees :
    - STATUS
    - ID_TYPE
    - ID_NO

    Si l'une de ces colonnes est absente de la feuille, la regle est
    simplement ignoree (aucune erreur n'est levee, aucune ligne n'est
    remontee).

    Une ligne est en anomalie si STATUS == "Active" ET qu'au moins
    l'une des conditions suivantes est vraie :
    - ID_NO est NULL, vide, ou compose uniquement d'espaces
    - ID_TYPE est NULL, vide, ou compose uniquement d'espaces

    Le resultat inclut une colonne supplementaire _business_reason,
    listant pour chaque ligne anormale la ou les raisons detectees
    (ex: "Missing ID_NO", "Missing ID_NO, Missing ID_TYPE").

    Les lignes entierement vides (padding de fin de fichier) sont
    exclues au prealable via Rule._exclude_fully_empty_rows() : elles
    ne sont pas de vraies lignes de donnees, donc pas des anomalies
    metier.
    """

    name: ClassVar[str] = "Active_User_Missing_KYC"
    severity: ClassVar[Severity] = Severity.CRITICAL
    description: ClassVar[str] = (
        "Compte actif dont le dossier KYC minimum (ID_TYPE / ID_NO) "
        "est incomplet."
    )
    version: ClassVar[str] = "1.0"

    #: Colonnes necessaires a l'evaluation de la regle. Toutes
    #: doivent etre presentes pour que la regle s'applique.
    REQUIRED_KYC_COLUMNS: ClassVar[List[str]] = [
        "STATUS",
        "ID_TYPE",
        "ID_NO",
    ]

    #: Aucune colonne n'est declaree obligatoire au niveau du moteur :
    #: leur absence est geree explicitement dans _analyze() pour ne
    #: jamais lever d'exception.
    required_columns: ClassVar[List[str]] = []

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        non_empty_rows = self._exclude_fully_empty_rows(df)

        if not all(c in df.columns for c in self.REQUIRED_KYC_COLUMNS):
            return non_empty_rows.filter(pl.lit(False)).with_columns(
                pl.lit("").alias("_business_reason")
            )

        status = pl.col("STATUS")
        id_no = pl.col("ID_NO")
        id_type = pl.col("ID_TYPE")

        id_no_filled = id_no.fill_null("")
        id_type_filled = id_type.fill_null("")

        is_active = status == "Active"

        reason_exprs = [
            pl.when(
                is_active
                & (id_no.is_null() | (id_no_filled.str.strip_chars() == ""))
            )
            .then(pl.lit("Missing ID_NO"))
            .otherwise(None),
            pl.when(
                is_active
                & (id_type.is_null() | (id_type_filled.str.strip_chars() == ""))
            )
            .then(pl.lit("Missing ID_TYPE"))
            .otherwise(None),
        ]

        business_reason_expr = (
            pl.concat_list(reason_exprs).list.drop_nulls().list.join(", ")
        )

        annotated = non_empty_rows.with_columns(
            business_reason_expr.alias("_business_reason")
        )
        return annotated.filter(pl.col("_business_reason") != "")


class InvalidIdentityDates(Rule):
    """
    Detecte les lignes presentant une piece d'identite dont les
    dates sont incoherentes.

    Colonnes analysees :
    - ID_ISSUE_DATE
    - ID_EXPIRY_DATE

    Si l'une de ces colonnes est absente de la feuille, la regle est
    simplement ignoree (aucune erreur n'est levee, aucune ligne n'est
    remontee).

    Une ligne est en anomalie lorsque les deux dates sont renseignees
    ET que ID_ISSUE_DATE est posterieure a ID_EXPIRY_DATE. Les lignes
    ou l'une des deux dates est absente sont ignorees (aucune
    comparaison n'est effectuee).

    Les colonnes peuvent etre de type Date ou Datetime : la
    comparaison porte uniquement sur leur valeur chronologique,
    jamais sur une representation textuelle.

    Le resultat inclut une colonne supplementaire _business_reason,
    contenant la raison detectee (ex: "ID_ISSUE_DATE is later than
    ID_EXPIRY_DATE").

    Les lignes entierement vides (padding de fin de fichier) sont
    exclues au prealable via Rule._exclude_fully_empty_rows() : elles
    ne sont pas de vraies lignes de donnees, donc pas des anomalies
    metier.
    """

    name: ClassVar[str] = "Identity_Dates_Inconsistency"
    severity: ClassVar[Severity] = Severity.CRITICAL
    description: ClassVar[str] = (
        "Piece d'identite dont la date d'emission est posterieure a "
        "sa date d'expiration."
    )
    version: ClassVar[str] = "1.0"

    #: Colonnes necessaires a l'evaluation de la regle. Toutes
    #: doivent etre presentes pour que la regle s'applique.
    REQUIRED_DATE_COLUMNS: ClassVar[List[str]] = [
        "ID_ISSUE_DATE",
        "ID_EXPIRY_DATE",
    ]

    #: Aucune colonne n'est declaree obligatoire au niveau du moteur :
    #: leur absence est geree explicitement dans _analyze() pour ne
    #: jamais lever d'exception.
    required_columns: ClassVar[List[str]] = []

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        non_empty_rows = self._exclude_fully_empty_rows(df)

        if not all(c in df.columns for c in self.REQUIRED_DATE_COLUMNS):
            return non_empty_rows.filter(pl.lit(False)).with_columns(
                pl.lit("").alias("_business_reason")
            )

        issue_date = pl.col("ID_ISSUE_DATE")
        expiry_date = pl.col("ID_EXPIRY_DATE")

        both_present = issue_date.is_not_null() & expiry_date.is_not_null()

        reason_exprs = [
            pl.when(both_present & (issue_date > expiry_date))
            .then(pl.lit("ID_ISSUE_DATE is later than ID_EXPIRY_DATE"))
            .otherwise(None),
        ]

        business_reason_expr = (
            pl.concat_list(reason_exprs).list.drop_nulls().list.join(", ")
        )

        annotated = non_empty_rows.with_columns(
            business_reason_expr.alias("_business_reason")
        )
        return annotated.filter(pl.col("_business_reason") != "")


class ModifiedBeforeCreated(Rule):
    """
    Detecte les lignes presentant une incoherence chronologique entre
    la date de creation et la date de modification de
    l'enregistrement.

    Colonnes analysees :
    - CREATED_ON
    - MODIFIED_ON

    Si l'une de ces colonnes est absente de la feuille, la regle est
    simplement ignoree (aucune erreur n'est levee, aucune ligne n'est
    remontee).

    Une ligne est en anomalie lorsque les deux dates sont renseignees
    ET que MODIFIED_ON est anterieure a CREATED_ON. Les lignes ou
    l'une des deux dates est absente sont ignorees (aucune
    comparaison n'est effectuee).

    Les colonnes peuvent etre de type Date ou Datetime : la
    comparaison porte uniquement sur leur valeur chronologique,
    jamais sur une representation textuelle.

    Le resultat inclut une colonne supplementaire _business_reason,
    contenant la raison detectee (ex: "MODIFIED_ON is earlier than
    CREATED_ON").

    Les lignes entierement vides (padding de fin de fichier) sont
    exclues au prealable via Rule._exclude_fully_empty_rows() : elles
    ne sont pas de vraies lignes de donnees, donc pas des anomalies
    metier.
    """

    name: ClassVar[str] = "Modified_Before_Created"
    severity: ClassVar[Severity] = Severity.HIGH
    description: ClassVar[str] = (
        "Enregistrement dont la date de modification est anterieure "
        "a sa date de creation."
    )
    version: ClassVar[str] = "1.0"

    #: Colonnes necessaires a l'evaluation de la regle. Toutes
    #: doivent etre presentes pour que la regle s'applique.
    REQUIRED_LIFECYCLE_COLUMNS: ClassVar[List[str]] = [
        "CREATED_ON",
        "MODIFIED_ON",
    ]

    #: Aucune colonne n'est declaree obligatoire au niveau du moteur :
    #: leur absence est geree explicitement dans _analyze() pour ne
    #: jamais lever d'exception.
    required_columns: ClassVar[List[str]] = []

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        non_empty_rows = self._exclude_fully_empty_rows(df)

        if not all(c in df.columns for c in self.REQUIRED_LIFECYCLE_COLUMNS):
            return non_empty_rows.filter(pl.lit(False)).with_columns(
                pl.lit("").alias("_business_reason")
            )

        created_on = pl.col("CREATED_ON")
        modified_on = pl.col("MODIFIED_ON")

        both_present = created_on.is_not_null() & modified_on.is_not_null()

        reason_exprs = [
            pl.when(both_present & (modified_on < created_on))
            .then(pl.lit("MODIFIED_ON is earlier than CREATED_ON"))
            .otherwise(None),
        ]

        business_reason_expr = (
            pl.concat_list(reason_exprs).list.drop_nulls().list.join(", ")
        )

        annotated = non_empty_rows.with_columns(
            business_reason_expr.alias("_business_reason")
        )
        return annotated.filter(pl.col("_business_reason") != "")


class IDTypeWithoutID(Rule):
    """
    Detecte les lignes presentant un type de piece d'identite
    renseigne alors que le numero de piece correspondant est absent.

    Colonnes analysees :
    - ID_TYPE
    - ID_NO

    Si l'une de ces colonnes est absente de la feuille, la regle est
    simplement ignoree (aucune erreur n'est levee, aucune ligne n'est
    remontee).

    Cette regle est independante de Active_User_Missing_KYC : elle
    s'applique quel que soit le STATUS de la ligne.

    Une ligne est en anomalie lorsque ID_TYPE est renseigne (non
    NULL, non vide, non compose uniquement d'espaces) ET que ID_NO
    est NULL, vide, ou compose uniquement d'espaces.

    Le resultat inclut une colonne supplementaire _business_reason,
    contenant la raison detectee (ex: "ID_TYPE present but ID_NO
    missing").

    Les lignes entierement vides (padding de fin de fichier) sont
    exclues au prealable via Rule._exclude_fully_empty_rows() : elles
    ne sont pas de vraies lignes de donnees, donc pas des anomalies
    metier.
    """

    name: ClassVar[str] = "ID_TYPE_Without_ID"
    severity: ClassVar[Severity] = Severity.HIGH
    description: ClassVar[str] = (
        "Type de piece d'identite renseigne alors que le numero de "
        "piece (ID_NO) est absent."
    )
    version: ClassVar[str] = "1.0"

    #: Colonnes necessaires a l'evaluation de la regle. Toutes
    #: doivent etre presentes pour que la regle s'applique.
    REQUIRED_ID_COLUMNS: ClassVar[List[str]] = [
        "ID_TYPE",
        "ID_NO",
    ]

    #: Aucune colonne n'est declaree obligatoire au niveau du moteur :
    #: leur absence est geree explicitement dans _analyze() pour ne
    #: jamais lever d'exception.
    required_columns: ClassVar[List[str]] = []

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        non_empty_rows = self._exclude_fully_empty_rows(df)

        if not all(c in df.columns for c in self.REQUIRED_ID_COLUMNS):
            return non_empty_rows.filter(pl.lit(False)).with_columns(
                pl.lit("").alias("_business_reason")
            )

        id_type = pl.col("ID_TYPE")
        id_no = pl.col("ID_NO")

        id_type_filled = id_type.fill_null("")
        id_no_filled = id_no.fill_null("")

        id_type_present = id_type_filled.str.strip_chars() != ""
        id_no_missing = id_no.is_null() | (id_no_filled.str.strip_chars() == "")

        reason_exprs = [
            pl.when(id_type_present & id_no_missing)
            .then(pl.lit("ID_TYPE present but ID_NO missing"))
            .otherwise(None),
        ]

        business_reason_expr = (
            pl.concat_list(reason_exprs).list.drop_nulls().list.join(", ")
        )

        annotated = non_empty_rows.with_columns(
            business_reason_expr.alias("_business_reason")
        )
        return annotated.filter(pl.col("_business_reason") != "")


class IDWithoutIDType(Rule):
    """
    Detecte les lignes presentant un numero de piece d'identite
    renseigne alors que le type de piece correspondant est absent.

    Colonnes analysees :
    - ID_NO
    - ID_TYPE

    Si l'une de ces colonnes est absente de la feuille, la regle est
    simplement ignoree (aucune erreur n'est levee, aucune ligne n'est
    remontee).

    Une ligne est en anomalie lorsque ID_NO est renseigne (non NULL,
    non vide, non compose uniquement d'espaces) ET que ID_TYPE est
    NULL, vide, ou compose uniquement d'espaces.

    Le resultat inclut une colonne supplementaire _business_reason,
    contenant la raison detectee (ex: "ID_NO present but ID_TYPE
    missing").

    Les lignes entierement vides (padding de fin de fichier) sont
    exclues au prealable via Rule._exclude_fully_empty_rows() : elles
    ne sont pas de vraies lignes de donnees, donc pas des anomalies
    metier.
    """

    name: ClassVar[str] = "ID_Without_ID_TYPE"
    severity: ClassVar[Severity] = Severity.HIGH
    description: ClassVar[str] = (
        "Numero de piece d'identite renseigne alors que le type de "
        "piece (ID_TYPE) est absent."
    )
    version: ClassVar[str] = "1.0"

    #: Colonnes necessaires a l'evaluation de la regle. Toutes
    #: doivent etre presentes pour que la regle s'applique.
    REQUIRED_ID_COLUMNS: ClassVar[List[str]] = [
        "ID_NO",
        "ID_TYPE",
    ]

    #: Aucune colonne n'est declaree obligatoire au niveau du moteur :
    #: leur absence est geree explicitement dans _analyze() pour ne
    #: jamais lever d'exception.
    required_columns: ClassVar[List[str]] = []

    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        non_empty_rows = self._exclude_fully_empty_rows(df)

        if not all(c in df.columns for c in self.REQUIRED_ID_COLUMNS):
            return non_empty_rows.filter(pl.lit(False)).with_columns(
                pl.lit("").alias("_business_reason")
            )

        id_no = pl.col("ID_NO")
        id_type = pl.col("ID_TYPE")

        id_no_filled = id_no.fill_null("")
        id_type_filled = id_type.fill_null("")

        id_no_present = id_no_filled.str.strip_chars() != ""
        id_type_missing = id_type.is_null() | (
            id_type_filled.str.strip_chars() == ""
        )

        reason_exprs = [
            pl.when(id_no_present & id_type_missing)
            .then(pl.lit("ID_NO present but ID_TYPE missing"))
            .otherwise(None),
        ]

        business_reason_expr = (
            pl.concat_list(reason_exprs).list.drop_nulls().list.join(", ")
        )

        annotated = non_empty_rows.with_columns(
            business_reason_expr.alias("_business_reason")
        )
        return annotated.filter(pl.col("_business_reason") != "")