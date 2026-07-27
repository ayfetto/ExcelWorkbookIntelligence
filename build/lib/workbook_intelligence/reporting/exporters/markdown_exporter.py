"""
markdown_exporter.py
----------------------------------------
Exports report to Markdown format.
Excel Workbook Intelligence Platform
"""

from pathlib import Path

from workbook_intelligence.core.report.report import Report
from workbook_intelligence.reporting.exporters.base_exporter import BaseExporter


class MarkdownExporter(BaseExporter):
    """Exports report to professional Markdown format."""

    def _export(self, report: Report, output_path: Path) -> None:
        """Export report as Markdown."""
        lines = []

        # Header
        lines.append(f"# {report.workbook_name} - Assessment Report\n")
        lines.append(f"**Generated:** {self._format_datetime(report.generated_at)}\n")
        lines.append(f"**Report ID:** {report.report_id}\n")

        # Executive Summary
        lines.append("## Executive Summary\n")
        lines.append(f"{report.executive_summary}\n")

        # Workbook Summary
        lines.append("## Workbook Summary\n")
        ws = report.workbook_summary
        lines.append(f"- **Total Findings:** {ws.get('total_findings', 0)}\n")
        lines.append(f"- **Total Explanations:** {ws.get('total_explanations', 0)}\n")
        if "severity_breakdown" in ws:
            lines.append("- **Severity Breakdown:**\n")
            for severity, count in ws["severity_breakdown"].items():
                lines.append(f"  - {severity}: {count}\n")

        # Assessment Results
        lines.append("## Assessment Results\n")
        for name, details in report.assessment_summary.items():
            lines.append(f"### {name}\n")
            lines.append(f"- **Score:** {self._format_score(details['score'])}\n")
            lines.append(f"- **Severity:** {details['severity']}\n")
            lines.append(f"- **Summary:** {details['summary']}\n")

        # Decisions
        lines.append("## Decisions\n")
        ds = report.decision_summary
        lines.append(f"**Total Decisions:** {ds.get('total_decisions', 0)}\n")
        if "decisions" in ds:
            for decision in ds["decisions"]:
                lines.append(f"- **{decision['title']}**\n")
                lines.append(f"  - Status: {decision['status']}\n")
                lines.append(f"  - Priority: {decision['priority']}\n")

        # Prioritized Actions
        lines.append("## Prioritized Action Plan\n")
        for i, action in enumerate(report.prioritized_actions, 1):
            lines.append(f"{i}. {action}\n")

        # Write to file
        with open(output_path, "w") as f:
            f.writelines(lines)
