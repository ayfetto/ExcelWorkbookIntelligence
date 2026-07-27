"""
executive_assessment.py
----------------------------------------
Executive assessment built from Finding objects.
Excel Workbook Intelligence Platform
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from math import log1p
from typing import Any, Dict, Iterable, Mapping, Optional, Sequence, Tuple
from uuid import uuid4


@dataclass(frozen=True)
class ExecutiveAssessmentPolicy:
    """Configurable weighting and sizing for executive assessment output."""

    severity_weight: float = 0.50
    priority_weight: float = 0.20
    confidence_weight: float = 0.10
    records_weight: float = 0.10
    correlation_weight: float = 0.10
    top_priorities_limit: int = 5
    key_risks_limit: int = 5
    recommended_actions_limit: int = 5
    correlated_issues_limit: int = 5
    excellent_threshold: float = 85.0
    healthy_threshold: float = 70.0
    watch_threshold: float = 50.0

    @classmethod
    def from_mapping(
        cls,
        mapping: Optional[Mapping[str, Any]],
    ) -> "ExecutiveAssessmentPolicy":
        if not mapping:
            return cls()

        return cls(
            severity_weight=_coerce_float(mapping.get("severity_weight"), cls.severity_weight),
            priority_weight=_coerce_float(mapping.get("priority_weight"), cls.priority_weight),
            confidence_weight=_coerce_float(
                mapping.get("confidence_weight"), cls.confidence_weight
            ),
            records_weight=_coerce_float(mapping.get("records_weight"), cls.records_weight),
            correlation_weight=_coerce_float(
                mapping.get("correlation_weight"), cls.correlation_weight
            ),
            top_priorities_limit=max(
                1, int(_coerce_float(mapping.get("top_priorities_limit"), cls.top_priorities_limit))
            ),
            key_risks_limit=max(
                1, int(_coerce_float(mapping.get("key_risks_limit"), cls.key_risks_limit))
            ),
            recommended_actions_limit=max(
                1,
                int(
                    _coerce_float(
                        mapping.get("recommended_actions_limit"),
                        cls.recommended_actions_limit,
                    )
                ),
            ),
            correlated_issues_limit=max(
                1,
                int(
                    _coerce_float(
                        mapping.get("correlated_issues_limit"), cls.correlated_issues_limit
                    )
                ),
            ),
            excellent_threshold=_coerce_float(
                mapping.get("excellent_threshold"), cls.excellent_threshold
            ),
            healthy_threshold=_coerce_float(
                mapping.get("healthy_threshold"), cls.healthy_threshold
            ),
            watch_threshold=_coerce_float(mapping.get("watch_threshold"), cls.watch_threshold),
        )


@dataclass(frozen=True)
class ExecutiveAssessment:
    """Global assessment synthesized only from Finding objects."""

    assessment_id: str = field(default_factory=lambda: str(uuid4()))
    health_score: float = 100.0
    overall_status: str = "Healthy"
    top_priorities: Tuple[str, ...] = field(default_factory=tuple)
    key_risks: Tuple[str, ...] = field(default_factory=tuple)
    recommended_actions: Tuple[str, ...] = field(default_factory=tuple)
    correlated_issues: Tuple[str, ...] = field(default_factory=tuple)
    summary: str = ""
    details: str = ""
    total_findings: int = 0
    correlated_finding_count: int = 0
    source_finding_titles: Tuple[str, ...] = field(default_factory=tuple)
    generated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    metadata: Dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_findings(
        cls,
        findings: Sequence[Any],
        policy: Optional[ExecutiveAssessmentPolicy] = None,
        metadata: Optional[Mapping[str, Any]] = None,
    ) -> "ExecutiveAssessment":
        """Build an executive assessment from a collection of findings."""
        policy = policy or ExecutiveAssessmentPolicy.from_mapping(
            metadata.get("executive_assessment_policy")
            if isinstance(metadata, Mapping)
            else None
        )

        normalized_findings = tuple(findings)
        if not normalized_findings:
            return cls(
                health_score=100.0,
                overall_status="Healthy",
                summary="No findings were detected.",
                details="Executive assessment was generated from an empty finding set.",
                metadata=dict(metadata or {}),
            )

        scored_findings = [
            _FindingSnapshot.from_finding(finding) for finding in normalized_findings
        ]
        scored_findings.sort(key=lambda item: (item.risk_score, item.severity_rank), reverse=True)

        health_score = cls._calculate_health_score(scored_findings, policy)
        overall_status = cls._determine_status(health_score, policy)

        top_priorities = cls._build_top_priorities(scored_findings, policy)
        key_risks = cls._build_key_risks(scored_findings, policy)
        recommended_actions = cls._build_recommended_actions(scored_findings, policy)
        correlated_issues = cls._build_correlated_issues(scored_findings, policy)

        summary = cls._build_summary(health_score, overall_status, scored_findings, correlated_issues)
        details = cls._build_details(scored_findings, correlated_issues)

        return cls(
            health_score=health_score,
            overall_status=overall_status,
            top_priorities=top_priorities,
            key_risks=key_risks,
            recommended_actions=recommended_actions,
            correlated_issues=correlated_issues,
            summary=summary,
            details=details,
            total_findings=len(scored_findings),
            correlated_finding_count=sum(1 for item in scored_findings if item.correlations),
            source_finding_titles=tuple(item.title for item in scored_findings),
            metadata=dict(metadata or {}),
        )

    @staticmethod
    def _calculate_health_score(
        findings: Sequence["_FindingSnapshot"],
        policy: ExecutiveAssessmentPolicy,
    ) -> float:
        total_risk = 0.0
        for finding in findings:
            total_risk += finding.risk_score

        average_risk = total_risk / max(len(findings), 1)
        score = 100.0 - average_risk
        return round(max(0.0, min(100.0, score)), 2)

    @staticmethod
    def _determine_status(score: float, policy: ExecutiveAssessmentPolicy) -> str:
        if score >= policy.excellent_threshold:
            return "Excellent"
        if score >= policy.healthy_threshold:
            return "Healthy"
        if score >= policy.watch_threshold:
            return "Watch"
        return "Critical"

    @classmethod
    def _build_top_priorities(
        cls,
        findings: Sequence["_FindingSnapshot"],
        policy: ExecutiveAssessmentPolicy,
    ) -> Tuple[str, ...]:
        top_findings = list(findings[: policy.top_priorities_limit])
        priorities = []
        for index, finding in enumerate(top_findings, start=1):
            priorities.append(
                f"{index}. {finding.title} - {finding.priority_level} priority "
                f"({finding.risk_score:.1f}/100 risk, {finding.affected_records} affected records)"
            )
        return tuple(priorities)

    @classmethod
    def _build_key_risks(
        cls,
        findings: Sequence["_FindingSnapshot"],
        policy: ExecutiveAssessmentPolicy,
    ) -> Tuple[str, ...]:
        risks = []
        for finding in findings[: policy.key_risks_limit]:
            risk_parts = [
                f"{finding.title} creates {finding.severity_label.lower()} risk",
                f"affecting {finding.affected_records} records",
            ]
            if finding.business_impact:
                risk_parts.append(f"impact: {finding.business_impact}")
            elif finding.summary:
                risk_parts.append(f"detail: {finding.summary}")
            risks.append("; ".join(risk_parts))
        return tuple(risks)

    @classmethod
    def _build_recommended_actions(
        cls,
        findings: Sequence["_FindingSnapshot"],
        policy: ExecutiveAssessmentPolicy,
    ) -> Tuple[str, ...]:
        actions = []
        seen = set()
        for finding in findings:
            for recommendation in finding.recommendations:
                if recommendation not in seen:
                    actions.append(recommendation)
                    seen.add(recommendation)
                if len(actions) >= policy.recommended_actions_limit:
                    return tuple(actions)

        for finding in findings:
            fallback = finding.recommendation or cls._fallback_action(finding)
            if fallback not in seen:
                actions.append(fallback)
                seen.add(fallback)
            if len(actions) >= policy.recommended_actions_limit:
                break
        return tuple(actions)

    @classmethod
    def _build_correlated_issues(
        cls,
        findings: Sequence["_FindingSnapshot"],
        policy: ExecutiveAssessmentPolicy,
    ) -> Tuple[str, ...]:
        issues = []
        for finding in findings:
            if not finding.correlations:
                continue

            target_titles = [corr["title"] for corr in finding.correlations]
            if not target_titles:
                continue

            scores = [corr["score"] for corr in finding.correlations]
            issue = (
                f"{finding.title} is correlated with {', '.join(target_titles)} "
                f"(avg score {sum(scores) / len(scores):.1f}/100)"
            )
            issues.append(issue)
            if len(issues) >= policy.correlated_issues_limit:
                break

        return tuple(issues)

    @staticmethod
    def _build_summary(
        health_score: float,
        overall_status: str,
        findings: Sequence["_FindingSnapshot"],
        correlated_issues: Sequence[str],
    ) -> str:
        pieces = [
            f"Executive assessment status: {overall_status}",
            f"health score {health_score:.1f}/100",
            f"based on {len(findings)} findings",
        ]
        if correlated_issues:
            pieces.append(f"{len(correlated_issues)} correlated issue groups identified")
        return ". ".join(pieces) + "."

    @staticmethod
    def _build_details(
        findings: Sequence["_FindingSnapshot"],
        correlated_issues: Sequence[str],
    ) -> str:
        highest = findings[0] if findings else None
        details = [
            f"Total findings analyzed: {len(findings)}",
        ]
        if highest:
            details.append(
                f"Top priority finding: {highest.title} ({highest.priority_level}, {highest.risk_score:.1f}/100 risk)"
            )
        if correlated_issues:
            details.append(f"Correlated issue groups: {len(correlated_issues)}")
        return " ".join(details)

    @staticmethod
    def _fallback_action(finding: "_FindingSnapshot") -> str:
        if finding.severity_label == "Critical":
            return f"Remediate {finding.title} immediately and validate the fix."
        if finding.severity_label == "High":
            return f"Prioritize remediation for {finding.title} and monitor recurrence."
        if finding.severity_label == "Medium":
            return f"Review {finding.title} and resolve the underlying data issue."
        return f"Monitor {finding.title} and address it if the pattern continues."


@dataclass(frozen=True)
class _FindingSnapshot:
    title: str
    summary: str
    business_impact: str
    recommendation: str
    recommendations: Tuple[str, ...]
    severity_label: str
    severity_rank: int
    confidence: float
    affected_records: int
    priority_score: float
    priority_level: str
    correlations: Tuple[Dict[str, Any], ...]
    risk_score: float

    @classmethod
    def from_finding(cls, finding: Any) -> "_FindingSnapshot":
        severity_label = _extract_severity_label(finding)
        severity_rank = _severity_rank(severity_label)
        confidence = _coerce_float(_get_attr(finding, "confidence", 0.0), 0.0)
        affected_records = _extract_affected_records(finding)
        priority_score = _coerce_float(
            _get_attr(finding, "priority_score", None),
            0.0,
        )
        priority_level = str(_get_attr(finding, "priority_level", severity_label) or severity_label)
        correlations = _normalize_correlations(_get_attr(finding, "correlations", ()))
        recommendation = _extract_recommendation(finding)
        recommendations = _extract_recommendations(finding)

        risk_score = _calculate_risk_score(
            severity_rank=severity_rank,
            priority_score=priority_score,
            confidence=confidence,
            affected_records=affected_records,
            correlations=correlations,
        )

        return cls(
            title=_extract_title(finding),
            summary=_extract_summary(finding),
            business_impact=_extract_business_impact(finding),
            recommendation=recommendation,
            recommendations=recommendations,
            severity_label=severity_label,
            severity_rank=severity_rank,
            confidence=confidence,
            affected_records=affected_records,
            priority_score=priority_score,
            priority_level=priority_level,
            correlations=correlations,
            risk_score=risk_score,
        )


def _calculate_risk_score(
    *,
    severity_rank: int,
    priority_score: float,
    confidence: float,
    affected_records: int,
    correlations: Tuple[Dict[str, Any], ...],
) -> float:
    severity_component = (severity_rank / 5.0) * 100.0
    priority_component = max(0.0, min(100.0, priority_score))
    confidence_component = max(0.0, min(100.0, confidence * 100.0))
    record_component = _records_component(affected_records)
    correlation_component = _correlation_component(correlations)

    score = (
        0.45 * severity_component
        + 0.25 * priority_component
        + 0.10 * confidence_component
        + 0.10 * record_component
        + 0.10 * correlation_component
    )
    return max(0.0, min(100.0, round(score, 2)))


def _records_component(affected_records: int) -> float:
    if affected_records <= 0:
        return 0.0
    return min(100.0, (log1p(affected_records) / log1p(100.0)) * 100.0)


def _correlation_component(correlations: Tuple[Dict[str, Any], ...]) -> float:
    if not correlations:
        return 0.0
    scores = [float(corr.get("score", 0.0)) for corr in correlations]
    return max(0.0, min(100.0, sum(scores) / len(scores)))


def _extract_title(finding: Any) -> str:
    title = _get_attr(finding, "title", None) or _get_attr(finding, "name", None)
    if isinstance(title, str) and title.strip():
        return title.strip()
    return finding.__class__.__name__


def _extract_summary(finding: Any) -> str:
    summary = _get_attr(finding, "summary", "")
    return str(summary).strip() if summary is not None else ""


def _extract_business_impact(finding: Any) -> str:
    impact = _get_attr(finding, "business_impact", "")
    return str(impact).strip() if impact is not None else ""


def _extract_recommendation(finding: Any) -> str:
    recommendation = _get_attr(finding, "recommendation", None)
    if isinstance(recommendation, str) and recommendation.strip():
        return recommendation.strip()

    recommendations = _get_attr(finding, "recommendations", ())
    if isinstance(recommendations, (list, tuple)):
        parts = []
        for item in recommendations:
            summary = str(_get_attr(item, "summary", "") or "").strip()
            action = str(_get_attr(item, "action", "") or "").strip()
            if summary:
                parts.append(summary)
            elif action:
                parts.append(action)
        if parts:
            return "; ".join(parts)

    return ""


def _extract_recommendations(finding: Any) -> Tuple[str, ...]:
    recommendations = _get_attr(finding, "recommendations", ())
    if isinstance(recommendations, (list, tuple)):
        formatted = []
        for item in recommendations:
            summary = str(_get_attr(item, "summary", "") or "").strip()
            action = str(_get_attr(item, "action", "") or "").strip()
            text = summary or action
            if text:
                formatted.append(text)
        return tuple(formatted)

    recommendation = _extract_recommendation(finding)
    return (recommendation,) if recommendation else tuple()


def _extract_severity_label(finding: Any) -> str:
    severity = _get_attr(finding, "severity", None)
    if hasattr(severity, "value"):
        return str(severity.value)
    if isinstance(severity, str) and severity.strip():
        return severity.strip()
    return "Info"


def _severity_rank(severity_label: str) -> int:
    severity_map = {
        "Critical": 5,
        "High": 4,
        "Medium": 3,
        "Low": 2,
        "Info": 1,
    }
    return severity_map.get(severity_label, 1)


def _extract_affected_records(finding: Any) -> int:
    candidates = (
        _get_attr(finding, "affected_rows", None),
        _get_attr(finding, "affected_records", None),
        _get_attr(finding, "rows_count", None),
    )
    for candidate in candidates:
        if candidate is not None:
            try:
                return max(0, int(candidate))
            except (TypeError, ValueError):
                continue

    dataframe = _get_attr(finding, "dataframe", None)
    if hasattr(dataframe, "height"):
        return max(0, int(dataframe.height))
    return 0


def _normalize_correlations(correlations: Any) -> Tuple[Dict[str, Any], ...]:
    normalized = []
    if not correlations:
        return tuple()

    for correlation in correlations:
        title = str(_get_attr(correlation, "target_title", "") or "").strip()
        score = _coerce_float(_get_attr(correlation, "correlation_score", 0.0), 0.0)
        if title:
            normalized.append({"title": title, "score": score})

    return tuple(sorted(normalized, key=lambda item: (-item["score"], item["title"])))


def _get_attr(obj: Any, name: str, default: Any = None) -> Any:
    return getattr(obj, name, default)


def _coerce_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default