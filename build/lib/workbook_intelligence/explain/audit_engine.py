"""
audit_engine.py
----------------------------------------
Infrastructure Audit (orchestration)
Excel Anomaly Detector

Ce module ne contient aucune logique metier et ne detecte aucune
anomalie. Il orchestre uniquement l'execution des profilers d'audit
existants (IdentifierProfiler, DateProfiler, DomainProfiler,
RelationshipProfiler) sur un Workbook (Dict[str, pl.DataFrame]) et
agrege leurs resultats.

AuditEngine ne modifie aucun DataFrame, n'effectue aucun calcul
supplementaire au-dela de ce que produisent les profilers existants,
et ne depend d'aucun composant existant (Rule, RuleEngine,
WorkbookEngine, WorkbookProfiler).
"""

from typing import Any, Dict

import polars as pl

from workbook_intelligence.understand.date_profiler import DateProfiler
from workbook_intelligence.understand.domain_profiler import DomainProfiler
from workbook_intelligence.understand.identifier_profiler import IdentifierProfiler
from workbook_intelligence.understand.relationship_profiler import RelationshipProfiler


class AuditEngine:
    """
    Orchestre l'execution de tous les profilers d'audit sur un
    Workbook, et agrege leurs resultats dans un dictionnaire unique.
    """

    def __init__(self, sheets: Dict[str, pl.DataFrame]):
        self.sheets = sheets

    def run(self) -> Dict[str, Any]:
        """
        Execute chaque profiler d'audit et retourne un dictionnaire
        unique regroupant leurs resultats :
        - "identifier" : profil IdentifierProfiler
        - "date" : profil DateProfiler
        - "domain" : profil DomainProfiler
        - "relationship" : profil RelationshipProfiler
        """
        return {
            "identifier": IdentifierProfiler(self.sheets).build_profile(),
            "date": DateProfiler(self.sheets).build_profile(),
            "domain": DomainProfiler(self.sheets).build_profile(),
            "relationship": RelationshipProfiler(self.sheets).build_profile(),
        }