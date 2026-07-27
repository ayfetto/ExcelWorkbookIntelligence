"""
json_exporter.py
----------------------------------------
Exports report to JSON format.
Excel Workbook Intelligence Platform
"""

import json
from pathlib import Path

from workbook_intelligence.core.report.report import Report
from workbook_intelligence.reporting.exporters.base_exporter import BaseExporter


class JSONExporter(BaseExporter):
    """Exports complete report to JSON format."""

    def _export(self, report: Report, output_path: Path) -> None:
        """Export report as JSON."""
        report_dict = {
            "report_id": report.report_id,
            "generated_at": self._format_datetime(report.generated_at),
            "workbook_name": report.workbook_name,
            "executive_summary": report.executive_summary,
            "workbook_summary": report.workbook_summary,
            "assessment_summary": report.assessment_summary,
            "decision_summary": report.decision_summary,
            "findings_summary": report.findings_summary,
            "explanations_summary": report.explanations_summary,
            "prioritized_actions": report.prioritized_actions,
            "metadata": report.metadata,
        }

        with open(output_path, "w") as f:
            json.dump(report_dict, f, indent=2, default=str)
