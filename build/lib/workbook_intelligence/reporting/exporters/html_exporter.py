"""
html_exporter.py
----------------------------------------
Exports report to HTML format.
Excel Workbook Intelligence Platform
"""

from pathlib import Path

from workbook_intelligence.core.report.report import Report
from workbook_intelligence.reporting.exporters.base_exporter import BaseExporter


class HTMLExporter(BaseExporter):
    """Exports report to interactive HTML format."""

    def _export(self, report: Report, output_path: Path) -> None:
        """Export report as HTML."""
        html = self._generate_html(report)
        with open(output_path, "w") as f:
            f.write(html)

    def _generate_html(self, report: Report) -> str:
        """Generate HTML report content."""
        ws = report.workbook_summary
        ds = report.decision_summary
        as_dict = report.assessment_summary

        severity_rows = ""
        if "severity_breakdown" in ws:
            for severity, count in ws["severity_breakdown"].items():
                severity_rows += f"<tr><td>{severity}</td><td>{count}</td></tr>\n"

        decisions_rows = ""
        if "decisions" in ds:
            for decision in ds["decisions"]:
                decisions_rows += (
                    f"<tr><td>{decision['title']}</td>"
                    f"<td>{decision['status']}</td>"
                    f"<td>{decision['priority']}</td></tr>\n"
                )

        assessment_rows = ""
        for name, details in as_dict.items():
            assessment_rows += (
                f"<tr><td>{name}</td>"
                f"<td>{self._format_score(details['score'])}</td>"
                f"<td>{details['severity']}</td></tr>\n"
            )

        actions_html = ""
        for i, action in enumerate(report.prioritized_actions, 1):
            actions_html += f"<li>{action}</li>\n"

        html = f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>{report.workbook_name} - Assessment Report</title>
    <style>
        body {{ font-family: Arial, sans-serif; margin: 20px; }}
        h1, h2, h3 {{ color: #333; }}
        table {{ border-collapse: collapse; width: 100%; margin: 10px 0; }}
        th, td {{ border: 1px solid #ddd; padding: 8px; text-align: left; }}
        th {{ background-color: #f2f2f2; }}
        .critical {{ color: #d32f2f; }}
        .high {{ color: #f57c00; }}
        .medium {{ color: #f9a825; }}
        .low {{ color: #2196f3; }}
        .approved {{ color: #388e3c; }}
        .blocked {{ color: #d32f2f; }}
    </style>
</head>
<body>
    <h1>{report.workbook_name}</h1>
    <p><strong>Generated:</strong> {self._format_datetime(report.generated_at)}</p>
    <p><strong>Report ID:</strong> {report.report_id}</p>

    <h2>Executive Summary</h2>
    <p>{report.executive_summary}</p>

    <h2>Workbook Summary</h2>
    <p>Total Findings: {ws.get('total_findings', 0)}</p>
    <p>Total Explanations: {ws.get('total_explanations', 0)}</p>
    <table>
        <tr><th>Severity</th><th>Count</th></tr>
        {severity_rows}
    </table>

    <h2>Assessment Results</h2>
    <table>
        <tr><th>Assessment</th><th>Score</th><th>Severity</th></tr>
        {assessment_rows}
    </table>

    <h2>Decisions</h2>
    <table>
        <tr><th>Decision</th><th>Status</th><th>Priority</th></tr>
        {decisions_rows}
    </table>

    <h2>Prioritized Action Plan</h2>
    <ol>
        {actions_html}
    </ol>

    <hr>
    <p><small>Excel Workbook Intelligence Platform v1.0</small></p>
</body>
</html>"""

        return html
