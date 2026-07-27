"""
rule_catalog.py
----------------------------------------
Read-only discovery catalog for registered rule metadata.
"""

from collections import defaultdict
from typing import Dict, Iterable, Optional, Tuple

from workbook_intelligence.core.utils.rule_metadata import RuleMetadata


class RuleCatalog:
    """Immutable, sorted view over existing RuleMetadata objects."""

    def __init__(self, metadata: Iterable[RuleMetadata]) -> None:
        metadata_by_id: Dict[str, RuleMetadata] = {}
        for rule_metadata in metadata:
            if rule_metadata.rule_id in metadata_by_id:
                raise ValueError(f"Duplicate rule metadata ID: {rule_metadata.rule_id}")
            metadata_by_id[rule_metadata.rule_id] = rule_metadata

        self._by_id = metadata_by_id
        self._rules = tuple(
            sorted(metadata_by_id.values(), key=lambda item: (item.category, item.name, item.rule_id))
        )
        grouped = defaultdict(list)
        for rule_metadata in self._rules:
            grouped[rule_metadata.category].append(rule_metadata)
        self._by_category = {
            category: tuple(sorted(items, key=lambda item: (item.name, item.rule_id)))
            for category, items in grouped.items()
        }

    @classmethod
    def from_registry(cls) -> "RuleCatalog":
        """Build a catalog from the existing rule registry metadata."""
        from workbook_intelligence.govern.registry import get_registered_rule_metadata

        return cls(get_registered_rule_metadata().values())

    def list_rules(self) -> Tuple[RuleMetadata, ...]:
        """List every registered rule, grouped order then alphabetical name order."""
        return self._rules

    def list_categories(self) -> Tuple[str, ...]:
        """List known categories alphabetically."""
        return tuple(sorted(self._by_category))

    def list_rules_by_category(self, category: str) -> Tuple[RuleMetadata, ...]:
        """List the category's rules alphabetically by name."""
        return self._by_category.get(category, tuple())

    def get_rule(self, rule_id: str) -> Optional[RuleMetadata]:
        """Retrieve a rule by its stable rule ID."""
        return self._by_id.get(rule_id)

    def export(self) -> Dict[str, object]:
        """Export catalog data as plain structured values for documentation."""
        return {
            "rules": [self._serialize(metadata) for metadata in self._rules],
            "categories": {
                category: [self._serialize(metadata) for metadata in self._by_category[category]]
                for category in self.list_categories()
            },
        }

    @staticmethod
    def _serialize(metadata: RuleMetadata) -> Dict[str, object]:
        return {
            "rule_id": metadata.rule_id,
            "name": metadata.name,
            "version": metadata.version,
            "category": metadata.category,
            "severity": metadata.severity.value,
            "description": metadata.description,
            "recommendation": metadata.recommendation,
            "tags": list(metadata.tags),
            "enabled": metadata.enabled,
            "owner": metadata.owner,
        }