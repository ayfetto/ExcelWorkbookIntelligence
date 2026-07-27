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

from dataclasses import dataclass, field, replace
from datetime import datetime, timezone
from enum import Enum
from math import log1p
from typing import Any, Dict, Mapping, Optional, Sequence, Tuple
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
class Correlation:
    """Relationship detected between two findings."""

    target_finding_id: UUID
    target_title: str = ""
    correlation_score: float = 0.0
    shared_record_keys: Tuple[str, ...] = field(default_factory=tuple)
    shared_metadata_keys: Tuple[str, ...] = field(default_factory=tuple)
    relationship_type: str = "related"
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class Finding:
    """Interpreted audit finding derived from a RuleResult."""

    finding_id: UUID = field(default_factory=uuid4)
    title: str = ""
    summary: str = ""
    business_impact: str = ""
    recommendation: str = ""
    priority: str = ""
    confidence: float = 0.0
    affected_records: int = 0
    severity: Severity = Severity.INFO
    metadata: Dict[str, Any] = field(default_factory=dict)
    correlations: Tuple[Correlation, ...] = field(default_factory=tuple)
    priority_policy: Optional["FindingPriorityPolicy"] = None
    priority_score: float = field(init=False)
    priority_level: str = field(init=False)
    ranking_order: int = field(init=False)

    def __post_init__(self) -> None:
        policy = self.priority_policy or FindingPriorityPolicy()
        score = policy.calculate_score(self)

        object.__setattr__(self, "priority_score", score)
        object.__setattr__(self, "priority_level", policy.level_for_score(score))
        object.__setattr__(self, "ranking_order", policy.ranking_order_for_score(score))

    def with_correlations(self, correlations: Sequence[Correlation]) -> "Finding":
        """Return a copy of the finding with attached correlations."""
        return replace(self, correlations=tuple(correlations))


@dataclass(frozen=True)
class FindingPriorityPolicy:
    """Configurable weighting used to score and rank findings."""

    severity_weight: float = 0.6
    affected_records_weight: float = 0.25
    confidence_weight: float = 0.15
    record_scale: float = 100.0
    critical_threshold: float = 85.0
    high_threshold: float = 70.0
    medium_threshold: float = 45.0

    @classmethod
    def from_mapping(
        cls,
        mapping: Optional[Mapping[str, Any]],
    ) -> "FindingPriorityPolicy":
        if not mapping:
            return cls()

        return cls(
            severity_weight=_coerce_float(mapping.get("severity_weight"), cls.severity_weight),
            affected_records_weight=_coerce_float(
                mapping.get("affected_records_weight"), cls.affected_records_weight
            ),
            confidence_weight=_coerce_float(
                mapping.get("confidence_weight"), cls.confidence_weight
            ),
            record_scale=max(
                1.0,
                _coerce_float(mapping.get("record_scale"), cls.record_scale),
            ),
            critical_threshold=_coerce_float(
                mapping.get("critical_threshold"), cls.critical_threshold
            ),
            high_threshold=_coerce_float(mapping.get("high_threshold"), cls.high_threshold),
            medium_threshold=_coerce_float(
                mapping.get("medium_threshold"), cls.medium_threshold
            ),
        )

    def calculate_score(self, finding: Finding) -> float:
        weights = (
            self.severity_weight,
            self.affected_records_weight,
            self.confidence_weight,
        )
        total_weight = sum(weight for weight in weights if weight > 0)
        if total_weight <= 0:
            total_weight = 1.0

        severity_component = (finding.severity.level / max(_SEVERITY_LEVELS.values())) * 100.0
        record_component = self._record_component(finding.affected_records)
        confidence_component = self._confidence_component(finding.confidence)

        raw_score = (
            max(self.severity_weight, 0.0) * severity_component
            + max(self.affected_records_weight, 0.0) * record_component
            + max(self.confidence_weight, 0.0) * confidence_component
        )
        return round(max(0.0, min(100.0, raw_score / total_weight)), 2)

    def level_for_score(self, score: float) -> str:
        if score >= self.critical_threshold:
            return "Critical"
        if score >= self.high_threshold:
            return "High"
        if score >= self.medium_threshold:
            return "Medium"
        return "Low"

    def ranking_order_for_score(self, score: float) -> int:
        return int(round((100.0 - score) * 10))

    def _record_component(self, affected_records: int) -> float:
        if affected_records <= 0:
            return 0.0

        capped_scale = max(1.0, self.record_scale)
        return min(100.0, (log1p(affected_records) / log1p(capped_scale)) * 100.0)

    @staticmethod
    def _confidence_component(confidence: float) -> float:
        return max(0.0, min(100.0, confidence * 100.0))


def _coerce_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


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
        include_in_report: Indique si ce resultat doit etre inclus
            dans les contenus de rapport exportes. N'affecte jamais
            l'execution de la regle dans RuleEngine.
        finding: Finding interpretee (titre, impact, recommandation,
            priorite, confiance, enregistrements affectes, severite),
            exploitable directement par les exports.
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
    include_in_report: bool = True
    finding: Optional[Finding] = None
    result_id: UUID = field(default_factory=uuid4)
    execution_datetime: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )
    metadata: Dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if self.finding is None:
            object.__setattr__(self, "finding", self._build_default_finding())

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

    def _build_default_finding(self) -> Finding:
        metadata = self.metadata or {}
        priority_policy = FindingPriorityPolicy.from_mapping(
            metadata.get("priority_policy")
            if isinstance(metadata.get("priority_policy"), Mapping)
            else metadata.get("finding_priority_policy")
            if isinstance(metadata.get("finding_priority_policy"), Mapping)
            else None
        )

        title = metadata.get("finding_title") or f"{self.rule_name}"
        summary = metadata.get("finding_summary") or self.description
        business_impact = metadata.get("business_impact", "")
        recommendation = self._resolve_recommendation(metadata)
        priority = metadata.get("priority") or self.severity.value

        try:
            confidence = float(metadata.get("confidence", 0.0))
        except (TypeError, ValueError):
            confidence = 0.0

        finding_metadata = dict(metadata)
        finding_metadata.setdefault("rule_name", self.rule_name)
        finding_metadata.setdefault("source_sheet", self.source_sheet)
        finding_metadata.setdefault("severity", self.severity.value)
        finding_metadata.setdefault("affected_records", self.rows_count)

        return Finding(
            finding_id=uuid4(),
            title=title,
            summary=summary,
            business_impact=business_impact,
            recommendation=recommendation,
            priority=priority,
            confidence=confidence,
            affected_records=self.rows_count,
            severity=self.severity,
            metadata=finding_metadata,
            priority_policy=priority_policy,
        )

    def _resolve_recommendation(self, metadata: Mapping[str, Any]) -> str:
        for key in (
            "recommendation",
            "finding_recommendation",
            "recommendation_summary",
            "action",
            "next_step",
            "next_steps",
            "remediation",
        ):
            value = metadata.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()

        recommendations = metadata.get("recommendations")
        if isinstance(recommendations, (list, tuple)):
            parts = [str(item).strip() for item in recommendations if str(item).strip()]
            if parts:
                return "; ".join(parts)

        return self._default_recommendation()

    def _default_recommendation(self) -> str:
        record_label = "record" if self.rows_count == 1 else "records"

        if self.severity == Severity.CRITICAL:
            return (
                f"Review and remediate the affected {record_label} immediately, "
                "then rerun the check to confirm the issue is resolved."
            )
        if self.severity == Severity.HIGH:
            return (
                f"Prioritize correction of the affected {record_label} and "
                "verify the upstream data source before the next export."
            )
        if self.severity == Severity.MEDIUM:
            return (
                f"Review the affected {record_label}, correct inconsistencies, "
                "and confirm the result with a follow-up validation."
            )
        return (
            f"Monitor the affected {record_label}, review the pattern, and "
            "take action if it persists."
        )

    @property
    def correlations(self) -> Tuple[Correlation, ...]:
        return self.finding.correlations

    @property
    def finding_id(self) -> UUID:
        return self.finding.finding_id