"""
csv_exporter.py
----------------------------------------
Exports report to multiple CSV files.
Excel Workbook Intelligence Platform
"""

import csv
from pathlib import Path

from workbook_intelligence.core.report.report import Report
from workbook_intelligence.reporting.exporters.base_exporter import BaseExporter


class CSVExporter(BaseExporter):
    """Exports report to multiple independent CSV files."""

    def _export(self, report: Report, output_path: Path) -> None:
        """Export report as multiple CSV files."""
        base_path = output_path.parent / output_path.stem

        # Export assessments
        self._export_assessments_csv(report, base_path / "assessments.csv")

        # Export decisions
        self._export_decisions_csv(report, base_path / "decisions.csv")

        # Export findings
        self._export_findings_csv(report, base_path / "findings.csv")

        # Export explanations
        self._export_explanations_csv(report, base_path / "explanations.csv")

        # Export actions
        self._export_actions_csv(report, base_path / "actions.csv")

    def _export_assessments_csv(self, report: Report, output_path: Path) -> None:
        """Export assessments to CSV."""
        with open(output_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Assessment", "Score", "Severity", "Summary"])
            for name, details in report.assessment_summary.items():
                writer.writerow([
                    name,
                    details["score"],
                    details["severity"],
                    details["summary"],
                ])

    def _export_decisions_csv(self, report: Report, output_path: Path) -> None:
        """Export decisions to CSV."""
        with open(output_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Decision", "Status", "Priority"])
            for decision in report.decision_summary.get("decisions", []):
                writer.writerow([
                    decision["title"],
                    decision["status"],
                    decision["priority"],
                ])

    def _export_findings_csv(self, report: Report, output_path: Path) -> None:
        """Export findings to CSV."""
        with open(output_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Finding ID", "Title", "Category", "Severity", "Confidence"])
            for finding in report.findings_summary.get("findings", []):
                writer.writerow([
                    finding["finding_id"],
                    finding["title"],
                    finding["category"],
                    finding["severity"],
                    finding["confidence"],
                ])

    def _export_explanations_csv(self, report: Report, output_path: Path) -> None:
        """Export explanations to CSV."""
        with open(output_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Explanation ID", "Title", "Summary"])
            for explanation in report.explanations_summary.get("explanations", []):
                writer.writerow([
                    explanation["explanation_id"],
                    explanation["title"],
                    explanation["summary"],
                ])

    def _export_actions_csv(self, report: Report, output_path: Path) -> None:
        """Export prioritized actions to CSV."""
        with open(output_path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["Priority", "Action"])
            for i, action in enumerate(report.prioritized_actions, 1):
                writer.writerow([i, action])
