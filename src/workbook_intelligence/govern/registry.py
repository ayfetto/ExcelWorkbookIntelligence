"""
registry.py
----------------------------------------
Registre des regles actives
Excel Anomaly Detector

Construit la liste des regles a executer a partir de
config/rules.yaml. main.py (et tout futur code d'orchestration) ne
connait que get_active_rules() : ajouter, desactiver ou reordonner
une regle se fait en editant le YAML, jamais ce fichier.
"""

from pathlib import Path
from typing import Dict, List, Type

import yaml

from workbook_intelligence.govern.duplicate_rules import (
    ExactDuplicateRows,
    ExternalCodeMultipleMSISDN,
    IDNOMultipleMSISDN,
    MSISDNMultipleExternalCode,
    REFERENCEIDDuplicate,
    REFERENCEIDMultipleMSISDN,
    USERCODEDuplicate,
    USERCODEMultipleMSISDN,
)
from workbook_intelligence.govern.null_rules import MissingValues
from workbook_intelligence.core.utils.rule_engine import Rule
from workbook_intelligence.core.utils.rule_metadata import RuleMetadata
from workbook_intelligence.core.utils.rule_result import Severity

#: Correspondance entre le "name" utilise dans rules.yaml et la
#: classe Python correspondante. Toute nouvelle regle doit y etre
#: ajoutee pour etre pilotable depuis la configuration.
RULE_REGISTRY: Dict[str, Type[Rule]] = {
    "ExternalCode_Multiple_MSISDN": ExternalCodeMultipleMSISDN,
    "MSISDN_Multiple_ExternalCode": MSISDNMultipleExternalCode,
    "IDNO_Multiple_MSISDN": IDNOMultipleMSISDN,
    "USER_CODE_Multiple_MSISDN": USERCODEMultipleMSISDN,
    "REFERENCE_ID_Multiple_MSISDN": REFERENCEIDMultipleMSISDN,
    "Exact_Duplicate_Rows": ExactDuplicateRows,
    "USER_CODE_Duplicate": USERCODEDuplicate,
    "REFERENCE_ID_Duplicate": REFERENCEIDDuplicate,
    "Missing_Values": MissingValues,
}

DEFAULT_CONFIG_PATH = (
    Path(__file__).resolve().parent.parent / "core" / "config" / "rules.yaml"
)


class RuleConfigError(Exception):
    """
    Levee lorsque config/rules.yaml est introuvable, mal forme, ou
    reference une regle absente de RULE_REGISTRY.

    Volontairement bruyante : un fichier de config invalide doit
    faire echouer le chargement, pas retomber silencieusement sur un
    comportement par defaut.
    """


def get_registered_rule_metadata() -> Dict[str, RuleMetadata]:
    """Return metadata for every rule known to the registry."""
    return {
        rule_name: rule_class().metadata
        for rule_name, rule_class in RULE_REGISTRY.items()
    }


def get_active_rule_metadata(
    config_path: Path = DEFAULT_CONFIG_PATH,
) -> List[RuleMetadata]:
    """Return metadata for active rules after YAML overrides are applied."""
    return [rule.metadata for rule in get_active_rules(config_path=config_path)]


def get_rule_catalog():
    """Return a read-only catalog for every rule known to the registry."""
    from workbook_intelligence.core.utils.rule_catalog import RuleCatalog

    return RuleCatalog(get_registered_rule_metadata().values())


def get_active_rules(config_path: Path = DEFAULT_CONFIG_PATH) -> List[Rule]:
    """
    Construit la liste des regles actives a partir du fichier YAML.

    Args:
        config_path: Chemin du fichier de configuration des regles.

    Returns:
        Liste des instances de Rule a executer, dans l'ordre du YAML.

    Raises:
        RuleConfigError: fichier absent, mal forme, cle 'name'
            manquante, regle inconnue de RULE_REGISTRY, ou severite
            invalide.
    """
    if not config_path.exists():
        raise RuleConfigError(
            f"Fichier de configuration introuvable : {config_path}"
        )

    with open(config_path, "r", encoding="utf-8") as f:
        try:
            data = yaml.safe_load(f)
        except yaml.YAMLError as exc:
            raise RuleConfigError(
                f"Fichier {config_path} mal forme : {exc}"
            ) from exc

    if not data or "rules" not in data:
        raise RuleConfigError(
            f"Fichier {config_path} : cle 'rules' manquante ou fichier vide."
        )

    active_rules: List[Rule] = []

    for entry in data["rules"]:
        rule_name = entry.get("name")

        if rule_name is None:
            raise RuleConfigError(
                f"Entree de {config_path} sans cle 'name' : {entry}"
            )

        if rule_name not in RULE_REGISTRY:
            raise RuleConfigError(
                f"Règle '{rule_name}' citée dans {config_path} mais absente "
                "de RULE_REGISTRY (faute de frappe, ou règle pas encore "
                "développée)."
            )

        if not entry.get("enabled", True):
            continue

        rule_instance = RULE_REGISTRY[rule_name]()

        severity_override = entry.get("severity")
        if severity_override is not None:
            try:
                # Surcharge volontaire d'un attribut normalement
                # defini au niveau classe (ClassVar) : cas d'usage
                # legitime (config operateur), mais a signaler pour
                # un futur linter/mypy strict.
                rule_instance.severity = Severity(severity_override)  # type: ignore[misc]
            except ValueError as exc:
                raise RuleConfigError(
                    f"Sévérité invalide '{severity_override}' pour la règle "
                    f"'{rule_name}'."
                ) from exc

        active_rules.append(rule_instance)

    return active_rules