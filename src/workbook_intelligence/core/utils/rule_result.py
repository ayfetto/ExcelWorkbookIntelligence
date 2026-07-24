"""
rule_result.py
----------------------------------------
Contrat de sortie standard des règles métier
Excel Anomaly Detector

Responsabilite unique : definir la structure de donnees immuable
retournee par toute regle du RuleEngine. Le ReportGenerator ne
connaitra jamais le detail d'une regle specifique, uniquement ce
contrat.
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any, Dict
from uuid import UUID, uuid4

import polars as pl

# Correspondance niveau -> poids numerique, utilisee par Severity.level.
_SEVERITY_LEVELS = {
    "Critical": 5,
    "High": 4,
    "Medium": 3,
    "Low": 2,
    "Info": 1,
}


class Severity(Enum):
    """Niveau de gravite d'une anomalie detectee par une regle."""

    CRITICAL = "Critical"
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"
    INFO = "Info"

    @property
    def level(self) -> int:
        """
        Poids numerique du niveau de gravite (5 = le plus critique,
        1 = le moins critique). Permet de trier des RuleResult par
        severite sans dictionnaire de correspondance ailleurs dans le
        projet, ex: sorted(results, key=lambda r: r.severity.level,
        reverse=True).
        """
        return _SEVERITY_LEVELS[self.value]


@dataclass(frozen=True)
class RuleResult:
    """
    Resultat immuable de l'execution d'une regle metier.

    Sert de contrat unique entre les regles (rules/), le RuleEngine
    (utils/rule_engine.py) et le ReportGenerator (utils/report_generator.py).
    Aucun de ces modules ne doit dependre d'un attribut en dehors de
    ce contrat.

    Attributes:
        rule_name: Identifiant lisible de la regle (ex:
            "ExternalCode_Multiple_MSISDN").
        severity: Niveau de gravite (Severity.CRITICAL, etc.).
        dataframe: Lignes concernees par l'anomalie, avec toutes les
            colonnes d'origine.
        description: Description metier de la regle, destinee au
            rapport final.
        duration_ms: Duree d'execution de la regle, en millisecondes.
        source_sheet: Nom de la feuille Excel analysee.
        rule_version: Version de la regle (utile si la logique metier
            evolue et que l'on doit tracer quelle version a produit
            quel resultat).
        result_id: Identifiant unique de cette execution, genere
            automatiquement. Permet de retrouver precisement un
            resultat dans les logs, l'Execution_Log du rapport, ou une
            future API, meme plusieurs mois plus tard.
        execution_datetime: Horodatage de l'execution, toujours en UTC
            (peu importe le fuseau horaire du poste qui execute le
            moteur : Dashboard, API, logs, Windows/Linux/Docker
            restent coherents entre eux).
        metadata: Informations complementaires libres (ex: nombre de
            groupes distincts detectes, nombre total de lignes
            analysees avant filtrage). Ne doit jamais contenir de
            donnees necessaires au fonctionnement du ReportGenerator
            ou du RuleEngine : uniquement des informations annexes.
    """

    rule_name: str
    severity: Severity
    dataframe: pl.DataFrame
    description: str
    duration_ms: float
    source_sheet: str
    rule_version: str
    result_id: UUID = field(default_factory=uuid4)
    execution_datetime: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    metadata: Dict[str, Any] = field(default_factory=dict)

    @property
    def rows_count(self) -> int:
        """
        Nombre de lignes concernees par l'anomalie.

        Calcule a partir du DataFrame plutot que stocke separement,
        pour eviter toute desynchronisation entre ce compteur et le
        contenu reel de `dataframe`.
        """
        return self.dataframe.height

    @property
    def has_anomalies(self) -> bool:
        """Indique si la regle a detecte au moins une anomalie."""
        return self.rows_count > 0