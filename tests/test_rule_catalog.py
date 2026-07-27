"""
test_rule_catalog.py
----------------------------------------
Tests du catalogue de regles descriptif.
"""

from workbook_intelligence.core.utils.rule_catalog import RuleCatalog
from workbook_intelligence.govern.registry import (
    RULE_REGISTRY,
    get_registered_rule_metadata,
    get_rule_catalog,
)


def test_catalog_contains_every_registered_rule():
    catalog = RuleCatalog.from_registry()

    assert {metadata.rule_id for metadata in catalog.list_rules()} == set(RULE_REGISTRY)


def test_catalog_groups_and_sorts_rules_by_category():
    catalog = RuleCatalog.from_registry()

    assert catalog.list_categories() == tuple(sorted(catalog.list_categories()))
    for category in catalog.list_categories():
        rules = catalog.list_rules_by_category(category)
        assert rules
        assert [rule.name for rule in rules] == sorted(rule.name for rule in rules)
        assert all(rule.category == category for rule in rules)


def test_catalog_retrieves_rule_by_id():
    catalog = get_rule_catalog()
    expected = get_registered_rule_metadata()["ExternalCode_Multiple_MSISDN"]

    assert catalog.get_rule("ExternalCode_Multiple_MSISDN") == expected
    assert catalog.get_rule("unknown-rule") is None


def test_catalog_exports_complete_structured_metadata():
    catalog = RuleCatalog.from_registry()
    exported = catalog.export()

    assert set(exported) == {"rules", "categories"}
    assert len(exported["rules"]) == len(RULE_REGISTRY)

    entry = next(
        item
        for item in exported["rules"]
        if item["rule_id"] == "ExternalCode_Multiple_MSISDN"
    )
    assert set(entry) == {
        "rule_id",
        "name",
        "version",
        "category",
        "severity",
        "description",
        "recommendation",
        "tags",
        "enabled",
        "owner",
    }
    assert isinstance(entry["tags"], list)
    assert isinstance(entry["enabled"], bool)
    assert entry["severity"] == "Critical"