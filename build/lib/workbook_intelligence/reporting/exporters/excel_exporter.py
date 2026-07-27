"""
excel_exporter.py
----------------------------------------
Exports report to Excel format with professional formatting.
Excel Workbook Intelligence Platform
"""

from pathlib import Path

from workbook_intelligence.core.report.report import Report
from workbook_intelligence.reporting.exporters.base_exporter import BaseExporter
from workbook_intelligence.reporting.worksheet_naming import WorksheetNameAllocator


class ExcelExporter(BaseExporter):
    """Exports report to Excel format with dashboard and multiple sheets."""

    def _export(self, report: Report, output_path: Path) -> None:
        """Export report as Excel workbook with multiple sheets."""
        try:
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
            from openpyxl.worksheet.datavalidation import DataValidation

            payload = self._prepare_export_payload(report)

            wb = Workbook()
            wb.remove(wb.active)
            worksheet_names = WorksheetNameAllocator()

            # Executive Summary sheet
            self._create_summary_sheet(wb, payload, worksheet_names)

            # Assessments sheet
            self._create_assessments_sheet(wb, payload, worksheet_names)

            # Decisions sheet
            self._create_decisions_sheet(wb, payload, worksheet_names)

            # Findings sheet
            self._create_findings_sheet(wb, payload, worksheet_names)

            # Explanations sheet
            self._create_explanations_sheet(wb, payload, worksheet_names)

            # Action Plan sheet
            self._create_action_plan_sheet(wb, payload, worksheet_names)

            # Metadata sheet
            self._create_metadata_sheet(wb, payload, worksheet_names)

            wb.save(output_path)

        except ImportError:
            # Fallback: create CSV export if openpyxl not available
            self._export_text_fallback(report, output_path)

    def _create_summary_sheet(self, wb, payload, worksheet_names: WorksheetNameAllocator):
        """Create executive summary sheet."""
        ws = wb.create_sheet(worksheet_names.next_name("Executive Summary"), 0)

        # Title
        ws["A1"] = payload["workbook_title"]
        ws["A1"].font = Font(size=14, bold=True)
        ws["A2"] = payload["generated_label"]

        # Summary sections
        row = 4
        ws[f"A{row}"] = "Executive Summary"
        ws[f"A{row}"].font = Font(bold=True)
        row += 1
        ws[f"A{row}"] = payload["executive_summary"]
        ws.merge_cells(f"A{row}:B{row+2}")

        row += 4
        ws[f"A{row}"] = "Workbook Metrics"
        ws[f"A{row}"].font = Font(bold=True)
        row += 1
        ws[f"A{row}"] = "Total Findings"
        ws[f"B{row}"] = payload["total_findings"]
        row += 1
        ws[f"A{row}"] = "Total Explanations"
        ws[f"B{row}"] = payload["total_explanations"]

    def _create_assessments_sheet(self, wb, payload, worksheet_names: WorksheetNameAllocator):
        """Create assessments sheet."""
        ws = wb.create_sheet(worksheet_names.next_name("Assessments"))

        # Headers
        headers = ["Assessment", "Score", "Severity", "Summary"]
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)

        # Data
        for assessment_row in payload["assessments_rows"]:
            ws.append(assessment_row)

        ws.auto_filter.ref = f"A1:D{ws.max_row}"

    def _create_decisions_sheet(self, wb, payload, worksheet_names: WorksheetNameAllocator):
        """Create decisions sheet."""
        ws = wb.create_sheet(worksheet_names.next_name("Decisions"))

        # Headers
        headers = ["Decision", "Status", "Priority", "Justification"]
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)

        # Data
        for decision_row in payload["decisions_rows"]:
            ws.append(decision_row)

        ws.auto_filter.ref = f"A1:D{ws.max_row}"

    def _create_findings_sheet(self, wb, payload, worksheet_names: WorksheetNameAllocator):
        """Create findings sheet."""
        ws = wb.create_sheet(worksheet_names.next_name("Findings"))

        # Headers
        headers = ["Finding ID", "Title", "Category", "Severity", "Confidence"]
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)

        # Data
        for finding_row in payload["findings_rows"]:
            ws.append(finding_row)

        ws.auto_filter.ref = f"A1:E{ws.max_row}"

    def _create_explanations_sheet(self, wb, payload, worksheet_names: WorksheetNameAllocator):
        """Create explanations sheet."""
        ws = wb.create_sheet(worksheet_names.next_name("Explanations"))

        # Headers
        headers = ["Explanation ID", "Title", "Summary"]
        ws.append(headers)
        for cell in ws[1]:
            cell.font = Font(bold=True)

        # Data
        for explanation_row in payload["explanations_rows"]:
            ws.append(explanation_row)

        ws.auto_filter.ref = f"A1:C{ws.max_row}"

    def _create_action_plan_sheet(self, wb, payload, worksheet_names: WorksheetNameAllocator):
        """Create prioritized action plan sheet."""
        ws = wb.create_sheet(worksheet_names.next_name("Action Plan"))

        ws["A1"] = "Prioritized Action Plan"
        ws["A1"].font = Font(size=12, bold=True)

        row = 3
        for i, action in enumerate(payload["prioritized_actions"], 1):
            ws[f"A{row}"] = f"{i}. {action}"
            row += 1

    def _create_metadata_sheet(self, wb, payload, worksheet_names: WorksheetNameAllocator):
        """Create metadata sheet."""
        ws = wb.create_sheet(worksheet_names.next_name("Metadata"))

        for metadata_row in payload["metadata_rows"]:
            ws.append(metadata_row)

    def _prepare_export_payload(self, report: Report) -> dict:
        return {
            "workbook_title": f"{report.workbook_name} - Assessment Report",
            "generated_label": f"Generated: {self._format_datetime(report.generated_at)}",
            "executive_summary": report.executive_summary,
            "total_findings": report.workbook_summary.get("total_findings", 0),
            "total_explanations": report.workbook_summary.get("total_explanations", 0),
            "assessments_rows": [
                (
                    name,
                    details["score"],
                    details["severity"],
                    details["summary"],
                )
                for name, details in report.assessment_summary.items()
            ],
            "decisions_rows": [
                (
                    decision_info["title"],
                    decision_info["status"],
                    decision_info["priority"],
                    None,
                )
                for decision_info in report.decision_summary.get("decisions", [])
            ],
            "findings_rows": [
                (
                    str(finding["finding_id"]),
                    finding["title"],
                    finding["category"],
                    finding["severity"],
                    finding["confidence"],
                )
                for finding in report.findings_summary.get("findings", [])
            ],
            "explanations_rows": [
                (
                    str(explanation["explanation_id"]),
                    explanation["title"],
                    explanation["summary"],
                )
                for explanation in report.explanations_summary.get("explanations", [])
            ],
            "prioritized_actions": list(report.prioritized_actions),
            "metadata_rows": [(key, str(value)) for key, value in report.metadata.items()],
        }

    def _export_text_fallback(self, report: Report, output_path: Path) -> None:
        """Fallback text export if openpyxl unavailable."""
        content = "Excel Export Not Available\n"
        content += "openpyxl library required for Excel export\n"
        content += f"Generated: {self._format_datetime(report.generated_at)}\n"
        with open(output_path, "w") as f:
            f.write(content)
