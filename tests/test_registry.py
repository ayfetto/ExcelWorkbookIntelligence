"""
test_registry.py
----------------------------------------
Tests du chargement de rules.yaml
Excel Anomaly Detector
"""

from pathlib import Path

import pytest

from workbook_intelligence.govern.duplicate_rules import ExternalCodeMultipleMSISDN
from workbook_intelligence.govern.registry import (
    RuleConfigError,
    get_active_rule_metadata,
    get_active_rules,
    get_registered_rule_metadata,
)
from workbook_intelligence.core.utils.rule_result import Severity


def _write_yaml(tmp_path: Path, content: str) -> Path:
    config_file = tmp_path / "rules.yaml"
    config_file.write_text(content, encoding="utf-8")
    return config_file


def test_loads_enabled_rules(tmp_path):
    config = _write_yaml(
        tmp_path,
        """
        rules:
          - name: ExternalCode_Multiple_MSISDN
            enabled: true
          - name: MSISDN_Multiple_ExternalCode
            enabled: false
        """,
    )

    rules = get_active_rules(config_path=config)

    assert len(rules) == 1
    assert isinstance(rules[0], ExternalCodeMultipleMSISDN)


def test_severity_override(tmp_path):
    config = _write_yaml(
        tmp_path,
        """
        rules:
          - name: ExternalCode_Multiple_MSISDN
            enabled: true
            severity: Low
        """,
    )

    rules = get_active_rules(config_path=config)

    assert rules[0].severity == Severity.LOW


def test_existing_rule_exposes_complete_default_metadata():
    metadata = ExternalCodeMultipleMSISDN().metadata

    assert metadata.rule_id == "ExternalCode_Multiple_MSISDN"
    assert metadata.name == "ExternalCode_Multiple_MSISDN"
    assert metadata.version == "1.0"
    assert metadata.category == "Governance"
    assert metadata.severity == Severity.CRITICAL
    assert metadata.description
    assert metadata.recommendation
    assert metadata.tags
    assert metadata.enabled is True
    assert metadata.owner is None


def test_registry_exposes_registered_rule_metadata():
    metadata_by_rule = get_registered_rule_metadata()

    assert "ExternalCode_Multiple_MSISDN" in metadata_by_rule
    assert (
        metadata_by_rule["ExternalCode_Multiple_MSISDN"].rule_id
        == "ExternalCode_Multiple_MSISDN"
    )


def test_active_metadata_reflects_yaml_severity_override(tmp_path):
    config = _write_yaml(
        tmp_path,
        """
        rules:
          - name: ExternalCode_Multiple_MSISDN
            enabled: true
            severity: Low
        """,
    )

    metadata = get_active_rule_metadata(config_path=config)

    assert len(metadata) == 1
    assert metadata[0].severity == Severity.LOW
    assert metadata[0].enabled is True


def test_unknown_rule_name_raises(tmp_path):
    config = _write_yaml(
        tmp_path,
        """
        rules:
          - name: Regle_Qui_Nexiste_Pas
            enabled: true
        """,
    )

    with pytest.raises(RuleConfigError):
        get_active_rules(config_path=config)


def test_missing_file_raises(tmp_path):
    missing_path = tmp_path / "does_not_exist.yaml"

    with pytest.raises(RuleConfigError):
        get_active_rules(config_path=missing_path)


def test_missing_rules_key_raises(tmp_path):
    config = _write_yaml(tmp_path, "not_rules: []")

    with pytest.raises(RuleConfigError):
        get_active_rules(config_path=config)
