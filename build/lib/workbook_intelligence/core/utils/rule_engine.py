"""
rule_engine.py
----------------------------------------
Base des regles metier
Excel Anomaly Detector

Contient la classe abstraite Rule, qui centralise tout ce qui est
commun a toutes les regles (chronometrage, validation des colonnes
requises, construction du RuleResult), via le patron Template Method.
Une regle concrete (rules/) n'implemente que la logique metier pure
dans _analyze().
"""

import time
import traceback
from abc import ABC, abstractmethod
from dataclasses import replace
from typing import ClassVar, List, Optional

import polars as pl

from workbook_intelligence.core.utils.rule_engine_report import RuleEngineReport, RuleExecutionError
from workbook_intelligence.core.utils.rule_metadata import RuleMetadata
from workbook_intelligence.core.utils.rule_result import Finding, RuleResult, Severity


class MissingColumnsError(Exception):
    """
    Levee lorsqu'une regle est executee sur un DataFrame qui ne
    contient pas toutes ses colonnes requises.

    Le RuleEngine pourra capturer cette exception specifiquement afin
    de continuer l'execution des autres regles plutot que d'arreter
    tout le batch d'analyse.
    """

    def __init__(self, rule_name: str, missing_columns: List[str]) -> None:
        self.rule_name = rule_name
        self.missing_columns = missing_columns
        super().__init__(
            f"Regle '{rule_name}' : colonnes requises manquantes : "
            f"{', '.join(missing_columns)}"
        )


class Rule(ABC):
    """
    Classe abstraite representant une regle de detection d'anomalie.

    Chaque regle concrete doit definir les attributs de classe
    (name, severity, description, version, required_columns) et
    implementer _analyze(). Elle ne doit jamais construire elle-meme
    un RuleResult ni gerer le chronometrage : execute() s'en charge.
    """

    #: Nom lisible de la regle, utilise comme rule_name dans RuleResult
    #: et comme nom de feuille dans le rapport final.
    name: ClassVar[str]

    #: Niveau de gravite par defaut de cette regle.
    severity: ClassVar[Severity]

    #: Description metier, destinee au rapport final.
    description: ClassVar[str]

    #: Version de la regle, pour tracer quelle logique a produit un
    #: resultat donne si la regle evolue dans le temps.
    version: ClassVar[str] = "1.0"

    #: Colonnes que le DataFrame doit contenir pour que cette regle
    #: puisse s'executer. Verifiees automatiquement par execute().
    required_columns: ClassVar[List[str]] = []

    #: Indique si le resultat de la regle doit etre inclus dans les
    #: contenus de rapport exportes. L'execution de la regle reste
    #: active dans le RuleEngine quel que soit ce parametre.
    include_in_report: ClassVar[bool] = True

    #: Metadonnees optionnelles specialisees. Lorsqu'elles ne sont
    #: pas declarees, la propriete metadata fournit une valeur complete
    #: a partir des attributs historiques de la regle.
    rule_metadata: ClassVar[Optional[RuleMetadata]] = None

    @property
    def metadata(self) -> RuleMetadata:
        """Expose the rule's reusable descriptive metadata."""
        if self.rule_metadata is not None:
            return replace(
                self.rule_metadata,
                severity=self.severity,
                enabled=self.rule_metadata.enabled,
            )

        return RuleMetadata(
            rule_id=self.name,
            name=self.name,
            version=self.version,
            category="Governance",
            severity=self.severity,
            description=self.description,
            recommendation=(
                "Review and remediate the identified records, then rerun "
                "the rule to confirm resolution."
            ),
            tags=("governance", self.__class__.__module__.rsplit(".", 1)[-1]),
            enabled=True,
        )

    # -----------------------------------------

    def execute(self, df: pl.DataFrame, source_sheet: str) -> RuleResult:
        """
        Execute la regle sur le DataFrame fourni et retourne un
        RuleResult complet.

        Centralise ce qui est commun a toutes les regles : validation
        des colonnes requises, chronometrage, assemblage du
        RuleResult. La logique metier pure est deleguee a _analyze().
        execution_datetime n'est pas passe explicitement : RuleResult le
        genere seul, en UTC, via son default_factory.

        Args:
            df: DataFrame complet de la feuille a analyser.
            source_sheet: Nom de la feuille analysee, reporte dans le
                RuleResult.

        Returns:
            RuleResult decrivant les anomalies detectees.

        Raises:
            MissingColumnsError: si une colonne requise par la regle
                est absente du DataFrame.
        """
        self._validate_columns(df)

        start = time.perf_counter()
        anomalies_df = self._analyze(df)
        duration_ms = (time.perf_counter() - start) * 1000

        return RuleResult(
            rule_name=self.name,
            severity=self.severity,
            dataframe=anomalies_df,
            description=self.description,
            duration_ms=duration_ms,
            source_sheet=source_sheet,
            rule_version=self.version,
            include_in_report=self.include_in_report,
            finding=self._build_finding(anomalies_df),
        )

    # -----------------------------------------

    def _validate_columns(self, df: pl.DataFrame) -> None:
        """
        Verifie que toutes les colonnes requises par cette regle sont
        presentes dans le DataFrame.

        Raises:
            MissingColumnsError: si au moins une colonne manque.
        """
        missing = [c for c in self.required_columns if c not in df.columns]

        if missing:
            raise MissingColumnsError(self.name, missing)

    # -----------------------------------------

    def _exclude_fully_empty_rows(self, df: pl.DataFrame) -> pl.DataFrame:
        """
        Exclut les lignes dont TOUTES les colonnes metier sont vides,
        quel que soit le type de la colonne (chaine vide "" pour les
        colonnes texte, valeur nulle pour les autres types).

        Les colonnes techniques (prefixees "_", ex: _row_id ajoute
        par l'orchestration) sont exclues du calcul : elles ne sont
        jamais vides par construction et ne sont pas des donnees
        metier.

        Methode partagee au niveau de Rule (pas dans une seule regle
        concrete), car reutilisee par plusieurs regles independantes
        (Exact_Duplicate_Rows, Missing_Values, et Valid_Records via
        la meme convention de colonnes techniques).

        Args:
            df: DataFrame a filtrer.

        Returns:
            DataFrame sans les lignes entierement vides.
        """
        business_columns = [
            c for c in df.columns if not c.startswith("_")
        ]

        if not business_columns:
            return df

        expressions = []

        for col in business_columns:
            dtype = df.schema[col]

            if dtype == pl.String:
                expressions.append(pl.col(col).fill_null("") != "")
            else:
                expressions.append(pl.col(col).is_not_null())

        return df.filter(pl.any_horizontal(expressions))

    def _build_finding(self, anomalies_df: pl.DataFrame) -> Finding:
        """
        Build a generic interpreted finding from current rule execution.

        This method is intentionally metadata-driven and generic so
        every rule can reuse it without embedding export-specific text.
        """
        return Finding(
            title=self.name,
            summary=self.description,
            business_impact="",
            recommendation="",
            priority=self.severity.value,
            confidence=0.0,
            affected_records=anomalies_df.height,
            severity=self.severity,
        )

    # -----------------------------------------

    @abstractmethod
    def _analyze(self, df: pl.DataFrame) -> pl.DataFrame:
        """
        Logique metier pure de la regle.

        Doit retourner uniquement les lignes du DataFrame concernees
        par l'anomalie (pas le DataFrame complet). Ne doit jamais
        construire de RuleResult ni gerer le chronometrage : c'est le
        role de execute().

        Args:
            df: DataFrame complet de la feuille a analyser.

        Returns:
            DataFrame filtre, ne contenant que les lignes en anomalie.
        """
        raise NotImplementedError


class RuleEngine:
    """
    Orchestrateur executant une liste de Rule sur une feuille et
    collectant les resultats dans un RuleEngineReport.

    Une regle qui echoue (colonnes manquantes, bug metier imprevu)
    n'interrompt jamais l'execution des regles suivantes : l'echec
    est capture et journalise dans RuleEngineReport.errors, pour que
    l'analyse complete reste disponible meme en cas de probleme
    isole sur une seule regle.
    """

    def __init__(self, rules: List[Rule]) -> None:
        """
        Args:
            rules: Liste des regles a executer, deja instanciees.
        """
        self.rules = rules

    # -----------------------------------------

    def run(self, df: pl.DataFrame, source_sheet: str) -> RuleEngineReport:
        """
        Execute toutes les regles sur le DataFrame fourni.

        Args:
            df: DataFrame complet de la feuille a analyser.
            source_sheet: Nom de la feuille analysee.

        Returns:
            RuleEngineReport regroupant les RuleResult obtenus et les
            RuleExecutionError des regles ayant echoue.
        """
        results = []
        errors = []

        for rule in self.rules:
            start = time.perf_counter()

            try:
                results.append(rule.execute(df, source_sheet))

            except Exception as exc:
                duration_ms = (time.perf_counter() - start) * 1000
                rule_name = getattr(rule, "name", rule.__class__.__name__)

                errors.append(
                    RuleExecutionError(
                        rule_name=rule_name,
                        exception_type=type(exc).__name__,
                        message=str(exc),
                        stack_trace=traceback.format_exc(),
                        duration_ms=duration_ms,
                    )
                )

        return RuleEngineReport(results=results, errors=errors)