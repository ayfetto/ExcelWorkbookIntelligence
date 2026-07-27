"""
finding_repository.py
----------------------------------------
In-memory repository for Findings.
Excel Anomaly Detector
"""

from collections import Counter
from typing import Dict, List

from workbook_intelligence.core.findings import Finding


class FindingRepository:
    def __init__(self) -> None:
        self._findings: List[Finding] = []

    def add_finding(self, finding: Finding) -> None:
        self._findings.append(finding)

    def add_findings(self, findings: List[Finding]) -> None:
        self._findings.extend(findings)

    def all_findings(self) -> List[Finding]:
        return list(self._findings)

    def filter_by_severity(self, severity: str) -> List[Finding]:
        return [
            finding
            for finding in self._findings
            if finding.severity.value == severity
        ]

    def filter_by_category(self, category: str) -> List[Finding]:
        return [
            finding
            for finding in self._findings
            if finding.category.value == category
        ]

    def statistics(self) -> Dict[str, int]:
        return Counter(finding.severity.value for finding in self._findings)
