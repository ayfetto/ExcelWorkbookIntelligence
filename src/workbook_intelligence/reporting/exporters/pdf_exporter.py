"""
pdf_exporter.py
----------------------------------------
Exports report to PDF format.
Excel Workbook Intelligence Platform
"""

from pathlib import Path

from workbook_intelligence.core.report.report import Report
from workbook_intelligence.reporting.exporters.base_exporter import BaseExporter


class PDFExporter(BaseExporter):
    """Exports report to PDF format for enterprise audit."""

    def _export(self, report: Report, output_path: Path) -> None:
        """
        Export report as PDF.

        Note: PDF export requires reportlab library.
        If not available, generates a text-based placeholder PDF.
        """
        try:
            from reportlab.lib.pagesizes import letter, A4
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
            from reportlab.lib.units import inch
            from reportlab.lib import colors

            # Create PDF document
            doc = SimpleDocTemplate(str(output_path), pagesize=letter)
            story = []
            styles = getSampleStyleSheet()

            # Title
            title_style = ParagraphStyle(
                "CustomTitle",
                parent=styles["Heading1"],
                fontSize=24,
                textColor=colors.HexColor("#1f4788"),
            )
            story.append(Paragraph(f"{report.workbook_name} - Assessment Report", title_style))
            story.append(Spacer(1, 0.3 * inch))

            # Executive Summary
            story.append(Paragraph("Executive Summary", styles["Heading2"]))
            story.append(Paragraph(report.executive_summary, styles["Normal"]))
            story.append(Spacer(1, 0.2 * inch))

            # Assessment Results
            story.append(Paragraph("Assessment Results", styles["Heading2"]))
            assessment_data = [["Assessment", "Score", "Severity"]]
            for name, details in report.assessment_summary.items():
                assessment_data.append([
                    name,
                    self._format_score(details["score"]),
                    details["severity"],
                ])
            table = Table(assessment_data)
            table.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 12),
                ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
                ("GRID", (0, 0), (-1, -1), 1, colors.black),
            ]))
            story.append(table)
            story.append(Spacer(1, 0.2 * inch))

            # Decisions
            story.append(Paragraph("Decisions", styles["Heading2"]))
            ds = report.decision_summary
            if "decisions" in ds:
                decision_data = [["Decision", "Status", "Priority"]]
                for decision in ds["decisions"]:
                    decision_data.append([
                        decision["title"],
                        decision["status"],
                        decision["priority"],
                    ])
                table = Table(decision_data)
                table.setStyle(TableStyle([
                    ("BACKGROUND", (0, 0), (-1, 0), colors.grey),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 12),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
                    ("GRID", (0, 0), (-1, -1), 1, colors.black),
                ]))
                story.append(table)
            story.append(Spacer(1, 0.2 * inch))

            # Prioritized Actions
            story.append(Paragraph("Prioritized Action Plan", styles["Heading2"]))
            actions_text = "<br/>".join(
                f"{i}. {action}" for i, action in enumerate(report.prioritized_actions, 1)
            )
            story.append(Paragraph(actions_text, styles["Normal"]))

            # Build PDF
            doc.build(story)

        except ImportError:
            # Fallback: create a text-based PDF if reportlab not available
            self._export_text_pdf(report, output_path)

    def _export_text_pdf(self, report: Report, output_path: Path) -> None:
        """Fallback text-based PDF export."""
        content = f"""
Excel Workbook Intelligence Platform - Assessment Report
{report.workbook_name}

Generated: {self._format_datetime(report.generated_at)}
Report ID: {report.report_id}

EXECUTIVE SUMMARY
{report.executive_summary}

WORKBOOK SUMMARY
Total Findings: {report.workbook_summary.get('total_findings', 0)}
Total Explanations: {report.workbook_summary.get('total_explanations', 0)}

ASSESSMENT RESULTS
"""
        for name, details in report.assessment_summary.items():
            content += f"\n{name}\n"
            content += f"  Score: {self._format_score(details['score'])}\n"
            content += f"  Severity: {details['severity']}\n"

        content += "\nDECISIONS\n"
        for decision in report.decision_summary.get("decisions", []):
            content += f"- {decision['title']} ({decision['status']})\n"

        content += "\nPRIORITIZED ACTION PLAN\n"
        for i, action in enumerate(report.prioritized_actions, 1):
            content += f"{i}. {action}\n"

        with open(output_path, "w") as f:
            f.write(content)
