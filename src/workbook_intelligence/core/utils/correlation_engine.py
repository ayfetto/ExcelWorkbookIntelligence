"""
correlation_engine.py
----------------------------------------
Generic correlation engine for findings.
Excel Anomaly Detector

Detects relationships between findings using shared record keys,
shared metadata signals, and optional explicit metadata links.
"""

from dataclasses import dataclass, replace
from itertools import combinations
from typing import Any, Dict, Iterable, Mapping, Optional, Sequence, Tuple

from workbook_intelligence.core.utils.rule_result import Correlation, Finding, RuleResult


@dataclass(frozen=True)
class CorrelationPolicy:
    """Configurable weighting used to compute correlation scores."""

    record_weight: float = 0.6
    metadata_weight: float = 0.3
    explicit_link_weight: float = 0.1
    threshold: float = 25.0
    explicit_link_score: float = 40.0
    record_keys: Tuple[str, ...] = (
        "affected_record_ids",
        "affected_rows_ids",
        "record_ids",
        "record_keys",
        "shared_record_ids",
        "shared_record_keys",
    )
    metadata_keys: Tuple[str, ...] = (
        "correlation_tags",
        "tags",
        "categories",
        "dimensions",
        "domains",
        "business_domains",
        "signals",
        "related_fields",
    )
    linked_finding_keys: Tuple[str, ...] = (
        "related_finding_ids",
        "linked_finding_ids",
        "correlated_finding_ids",
        "related_findings",
    )

    @classmethod
    def from_mapping(
        cls,
        mapping: Optional[Mapping[str, Any]],
    ) -> "CorrelationPolicy":
        if not mapping:
            return cls()

        return cls(
            record_weight=_coerce_float(mapping.get("record_weight"), cls.record_weight),
            metadata_weight=_coerce_float(mapping.get("metadata_weight"), cls.metadata_weight),
            explicit_link_weight=_coerce_float(
                mapping.get("explicit_link_weight"), cls.explicit_link_weight
            ),
            threshold=_coerce_float(mapping.get("threshold"), cls.threshold),
            explicit_link_score=_coerce_float(
                mapping.get("explicit_link_score"), cls.explicit_link_score
            ),
        )


class CorrelationEngine:
    """Correlates findings without depending on RuleEngine execution."""

    def __init__(self, policy: Optional[CorrelationPolicy] = None) -> None:
        self.policy = policy or CorrelationPolicy()

    def correlate(self, findings: Sequence[Finding]) -> Tuple[Finding, ...]:
        """Return a new tuple of findings with populated correlations."""
        findings = tuple(findings)
        if len(findings) < 2:
            return findings

        correlation_map: Dict[Any, list[Correlation]] = {
            finding.finding_id: [] for finding in findings
        }
        signal_index = {
            finding.finding_id: self._extract_signals(finding) for finding in findings
        }

        for left, right in combinations(findings, 2):
            left_signals = signal_index[left.finding_id]
            right_signals = signal_index[right.finding_id]

            shared_records = left_signals["records"] & right_signals["records"]
            shared_metadata = left_signals["metadata"] & right_signals["metadata"]
            explicit_link = self._has_explicit_link(left_signals, right_signals)

            score = self._score_correlation(
                shared_records=shared_records,
                left_record_count=len(left_signals["records"]),
                right_record_count=len(right_signals["records"]),
                shared_metadata=shared_metadata,
                left_metadata_count=len(left_signals["metadata"]),
                right_metadata_count=len(right_signals["metadata"]),
                explicit_link=explicit_link,
            )

            if score < self.policy.threshold and not explicit_link and not shared_records and not shared_metadata:
                continue

            relationship_type = self._relationship_type(
                has_records=bool(shared_records),
                has_metadata=bool(shared_metadata),
                explicit_link=explicit_link,
            )

            left_correlation = Correlation(
                target_finding_id=right.finding_id,
                target_title=right.title,
                correlation_score=score,
                shared_record_keys=tuple(sorted(shared_records)),
                shared_metadata_keys=tuple(sorted(shared_metadata)),
                relationship_type=relationship_type,
                metadata={
                    "shared_record_count": len(shared_records),
                    "shared_metadata_count": len(shared_metadata),
                    "explicit_link": explicit_link,
                },
            )
            right_correlation = Correlation(
                target_finding_id=left.finding_id,
                target_title=left.title,
                correlation_score=score,
                shared_record_keys=tuple(sorted(shared_records)),
                shared_metadata_keys=tuple(sorted(shared_metadata)),
                relationship_type=relationship_type,
                metadata={
                    "shared_record_count": len(shared_records),
                    "shared_metadata_count": len(shared_metadata),
                    "explicit_link": explicit_link,
                },
            )

            correlation_map[left.finding_id].append(left_correlation)
            correlation_map[right.finding_id].append(right_correlation)

        return tuple(
            finding.with_correlations(self._sort_correlations(correlation_map[finding.finding_id]))
            for finding in findings
        )

    def correlate_rule_results(self, results: Sequence[RuleResult]) -> Tuple[RuleResult, ...]:
        """Return new rule results with correlated findings attached."""
        results = tuple(results)
        correlated_findings = self.correlate([result.finding for result in results])
        return tuple(
            replace(result, finding=finding)
            for result, finding in zip(results, correlated_findings, strict=True)
        )

    def _score_correlation(
        self,
        *,
        shared_records: set[str],
        left_record_count: int,
        right_record_count: int,
        shared_metadata: set[str],
        left_metadata_count: int,
        right_metadata_count: int,
        explicit_link: bool,
    ) -> float:
        record_score = self._set_overlap_score(shared_records, left_record_count, right_record_count)
        metadata_score = self._set_overlap_score(
            shared_metadata, left_metadata_count, right_metadata_count
        )

        raw_score = (
            max(self.policy.record_weight, 0.0) * record_score
            + max(self.policy.metadata_weight, 0.0) * metadata_score
            + max(self.policy.explicit_link_weight, 0.0) * (100.0 if explicit_link else 0.0)
        )

        score = max(0.0, min(100.0, raw_score))
        if explicit_link:
            score = max(score, self.policy.explicit_link_score)
        return round(score, 2)

    @staticmethod
    def _set_overlap_score(shared: set[str], left_count: int, right_count: int) -> float:
        if not shared:
            return 0.0

        denominator = max(left_count, right_count, 1)
        return min(100.0, (len(shared) / denominator) * 100.0)

    def _has_explicit_link(self, left: Dict[str, set[str]], right: Dict[str, set[str]]) -> bool:
        if not left["linked"] and not right["linked"]:
            return False

        left_targets = left["linked"]
        right_targets = right["linked"]
        return bool(
            {right["id"], right["title"], right["rule_name"]} & left_targets
            or {left["id"], left["title"], left["rule_name"]} & right_targets
        )

    def _extract_signals(self, finding: Finding) -> Dict[str, set[str]]:
        metadata = finding.metadata or {}
        record_signals: set[str] = set()
        metadata_signals: set[str] = set()
        linked_signals: set[str] = set()

        for key in self.policy.record_keys:
            record_signals.update(_flatten_signals(metadata.get(key)))

        for key in self.policy.metadata_keys:
            metadata_signals.update(_flatten_signals(metadata.get(key)))

        for key in self.policy.linked_finding_keys:
            linked_signals.update(_flatten_signals(metadata.get(key)))

        metadata_signals.update(_flatten_signals(metadata.get("source_sheet")))
        metadata_signals.update(_flatten_signals(metadata.get("affected_columns")))

        return {
            "id": {str(finding.finding_id)},
            "title": {finding.title.strip()} if finding.title.strip() else set(),
            "rule_name": {str(metadata.get("rule_name", "")).strip()} if metadata.get("rule_name") else set(),
            "records": record_signals,
            "metadata": metadata_signals,
            "linked": linked_signals,
        }

    @staticmethod
    def _sort_correlations(correlations: Iterable[Correlation]) -> Tuple[Correlation, ...]:
        return tuple(sorted(correlations, key=lambda corr: (-corr.correlation_score, corr.target_title)))

    @staticmethod
    def _relationship_type(*, has_records: bool, has_metadata: bool, explicit_link: bool) -> str:
        labels = []
        if has_records:
            labels.append("shared_records")
        if has_metadata:
            labels.append("shared_metadata")
        if explicit_link:
            labels.append("explicit_link")
        return "+".join(labels) if labels else "related"


def _flatten_signals(value: Any) -> set[str]:
    signals: set[str] = set()

    if value is None:
        return signals

    if isinstance(value, Mapping):
        for key, nested in value.items():
            signals.add(str(key).strip())
            signals.update(_flatten_signals(nested))
        return signals

    if isinstance(value, (list, tuple, set)):
        for item in value:
            signals.update(_flatten_signals(item))
        return signals

    text = str(value).strip()
    if text:
        signals.add(text)
    return signals


def _coerce_float(value: Any, default: float) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default