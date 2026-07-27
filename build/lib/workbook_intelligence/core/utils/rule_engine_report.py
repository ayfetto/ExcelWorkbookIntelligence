"""
rule_engine_report.py
----------------------------------------
Contrats de sortie du RuleEngine
Excel Anomaly Detector

Separe du contrat par-regle (RuleResult, dans rule_result.py) : ici,
on definit le contrat au niveau du batch complet d'execution
(plusieurs regles sur une feuille), consomme par le ReportGenerator
pour les feuilles Execution_Log et Statistics.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import List

from workbook_intelligence.core.utils.rule_result import RuleResult


@dataclass(frozen=True)
class RuleExecutionError:
    """
    Erreur survenue lors de l'execution d'une regle.

    Volontairement distincte de RuleResult : une regle en erreur n'a
    produit aucune anomalie exploitable, uniquement un diagnostic.

    Attributes:
        rule_name: Nom de la regle qui a echoue.
        exception_type: Nom de la classe de l'exception (ex:
            "MissingColumnsError", "ZeroDivisionError").
        message: Message de l'exception.
        stack_trace: Trace complete, pour le debogage approfondi.
        duration_ms: Temps ecoule avant l'echec, en millisecondes.
        execution_datetime: Horodatage de la tentative, en UTC.
    """

    rule_name: str
    exception_type: str
    message: str
    stack_trace: str
    duration_ms: float
    execution_datetime: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )


@dataclass(frozen=True)
class RuleEngineReport:
    """
    Rapport complet de l'execution d'un ensemble de regles sur une
    feuille : resultats obtenus et erreurs rencontrees.

    Attributes:
        results: RuleResult des regles executees avec succes.
        errors: RuleExecutionError des regles ayant echoue.
    """

    results: List[RuleResult] = field(default_factory=list)
    errors: List[RuleExecutionError] = field(default_factory=list)

    @property
    def success_count(self) -> int:
        """Nombre de regles executees avec succes."""
        return len(self.results)

    @property
    def failure_count(self) -> int:
        """Nombre de regles ayant echoue."""
        return len(self.errors)

    @property
    def total_duration_ms(self) -> float:
        """Duree cumulee de toutes les tentatives (succes et echecs)."""
        return sum(r.duration_ms for r in self.results) + sum(
            e.duration_ms for e in self.errors
        )
