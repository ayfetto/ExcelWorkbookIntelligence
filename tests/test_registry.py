"""
test_registry.py
----------------------------------------
Tests du chargement de rules.yaml
Excel Anomaly Detector
"""

from pathlib import Path

import pytest

from workbook_intelligence.govern.duplicate_rules import ExternalCodeMultipleMSISDN
from workbook_intelligence.govern.registry import RuleConfigError, get_active_rules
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
