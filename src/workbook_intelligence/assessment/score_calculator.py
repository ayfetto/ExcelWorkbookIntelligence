"""
score_calculator.py
----------------------------------------
Deterministic score calculation utilities.
Excel Workbook Intelligence Platform
"""

from typing import List

from workbook_intelligence.core.findings.enums import FindingCategory, FindingSeverity


class ScoreCalculator:
    """
    Calculates workbook quality scores using deterministic formulas.

    All scores are clamped between 0 and 100.
    """

    @staticmethod
    def calculate_quality_score(findings: List) -> float:
        """
        Calculate quality score based on data quality findings.

        Evaluates:
        - completeness issues
        - data quality findings
        - low severity findings impact

        Deductions:
        - CRITICAL: -20 per finding
        - HIGH: -15 per finding
        - MEDIUM: -8 per finding
        - LOW: -3 per finding
        - INFO: -1 per finding

        Args:
            findings: List of Finding objects.

        Returns:
            Score between 0 and 100.
        """
        score = 100.0
        severity_deductions = {
            FindingSeverity.CRITICAL: 20,
            FindingSeverity.HIGH: 15,
            FindingSeverity.MEDIUM: 8,
            FindingSeverity.LOW: 3,
            FindingSeverity.INFO: 1,
        }

        for finding in findings:
            if finding.category in (
                FindingCategory.QUALITY,
                FindingCategory.SCHEMA,
                FindingCategory.STRUCTURAL,
            ):
                deduction = severity_deductions.get(finding.severity, 0)
                score -= deduction

        return max(0, min(100, score))

    @staticmethod
    def calculate_integrity_score(findings: List) -> float:
        """
        Calculate integrity score based on relationship and identifier findings.

        Evaluates:
        - duplicate identifiers
        - broken relationships
        - integrity issues

        Deductions:
        - CRITICAL: -25 per finding
        - HIGH: -18 per finding
        - MEDIUM: -10 per finding
        - LOW: -4 per finding

        Args:
            findings: List of Finding objects.

        Returns:
            Score between 0 and 100.
        """
        score = 100.0
        severity_deductions = {
            FindingSeverity.CRITICAL: 25,
            FindingSeverity.HIGH: 18,
            FindingSeverity.MEDIUM: 10,
            FindingSeverity.LOW: 4,
            FindingSeverity.INFO: 1,
        }

        for finding in findings:
            if finding.category in (
                FindingCategory.IDENTIFIER,
                FindingCategory.RELATIONSHIP,
            ):
                deduction = severity_deductions.get(finding.severity, 0)
                score -= deduction

        return max(0, min(100, score))

    @staticmethod
    def calculate_compliance_score(findings: List) -> float:
        """
        Calculate compliance score based on rule violations and critical findings.

        Evaluates:
        - mandatory rules
        - high severity findings
        - critical findings

        Deductions:
        - CRITICAL: -30 per finding
        - HIGH: -20 per finding
        - MEDIUM: -12 per finding
        - LOW: -5 per finding

        Args:
            findings: List of Finding objects.

        Returns:
            Score between 0 and 100.
        """
        score = 100.0
        severity_deductions = {
            FindingSeverity.CRITICAL: 30,
            FindingSeverity.HIGH: 20,
            FindingSeverity.MEDIUM: 12,
            FindingSeverity.LOW: 5,
            FindingSeverity.INFO: 1,
        }

        for finding in findings:
            if finding.category in (
                FindingCategory.GOVERNANCE,
                FindingCategory.ENTITY,
            ):
                deduction = severity_deductions.get(finding.severity, 0)
                score -= deduction

        # Also penalize high/critical findings from other categories
        for finding in findings:
            if finding.severity in (FindingSeverity.CRITICAL, FindingSeverity.HIGH):
                if finding.category not in (
                    FindingCategory.GOVERNANCE,
                    FindingCategory.ENTITY,
                ):
                    deduction = severity_deductions.get(finding.severity, 0)
                    score -= deduction * 0.5

        return max(0, min(100, score))

    @staticmethod
    def calculate_health_score(quality: float, integrity: float, compliance: float) -> float:
        """
        Calculate overall workbook health score.

        Weighted average:
        - Quality: 30%
        - Integrity: 35%
        - Compliance: 35%

        Args:
            quality: Quality score (0-100).
            integrity: Integrity score (0-100).
            compliance: Compliance score (0-100).

        Returns:
            Health score between 0 and 100.
        """
        health = (quality * 0.30) + (integrity * 0.35) + (compliance * 0.35)
        return max(0, min(100, health))

    @staticmethod
    def severity_from_score(score: float) -> str:
        """
        Determine severity level from score.

        Args:
            score: Score between 0 and 100.

        Returns:
            Severity level: CRITICAL, HIGH, MEDIUM, LOW, INFO.
        """
        if score < 20:
            return "CRITICAL"
        elif score < 40:
            return "HIGH"
        elif score < 60:
            return "MEDIUM"
        elif score < 80:
            return "LOW"
        else:
            return "INFO"
