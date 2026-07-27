"""
export_manager.py
----------------------------------------
Manager for exporting reports to multiple formats.
Excel Workbook Intelligence Platform
"""

from pathlib import Path

from workbook_intelligence.core.report.report import Report
from workbook_intelligence.reporting.exporters.csv_exporter import CSVExporter
from workbook_intelligence.reporting.exporters.excel_exporter import ExcelExporter
from workbook_intelligence.reporting.exporters.html_exporter import HTMLExporter
from workbook_intelligence.reporting.exporters.json_exporter import JSONExporter
from workbook_intelligence.reporting.exporters.markdown_exporter import MarkdownExporter
from workbook_intelligence.reporting.exporters.pdf_exporter import PDFExporter


class ExportManager:
    """
    Manager for exporting reports to multiple formats.

    Responsibilities:
    - Dispatch exports through exporter implementations
    - Support multiple formats simultaneously
    - Handle file I/O and error management
    """

    def __init__(self):
        self._exporters = {
            "json": JSONExporter(),
            "markdown": MarkdownExporter(),
            "html": HTMLExporter(),
            "pdf": PDFExporter(),
            "excel": ExcelExporter(),
            "csv": CSVExporter(),
        }

    def export_all(self, report: Report, output_dir: Path) -> dict:
        """
        Export report to all available formats.

        Args:
            report: Report object to export.
            output_dir: Directory where files will be written.

        Returns:
            Dictionary with format as key and success status as value.
        """
        output_dir.mkdir(parents=True, exist_ok=True)

        results = {}
        for format_name, exporter in self._exporters.items():
            try:
                output_path = self._get_output_path(report, output_dir, format_name)
                exporter.export(report, output_path)
                results[format_name] = {"status": "success", "path": str(output_path)}
            except Exception as e:
                results[format_name] = {"status": "error", "error": str(e)}

        return results

    def export_format(self, report: Report, output_path: Path, format_name: str) -> None:
        """
        Export report to specific format.

        Args:
            report: Report object to export.
            output_path: Path where file will be written.
            format_name: Format name (json, markdown, html, pdf, excel, csv).

        Raises:
            ValueError: If format is not supported.
            IOError: If export fails.
        """
        if format_name not in self._exporters:
            raise ValueError(
                f"Unsupported format: {format_name}. "
                f"Supported: {', '.join(self._exporters.keys())}"
            )

        exporter = self._exporters[format_name]
        exporter.export(report, output_path)

    def _get_output_path(self, report: Report, output_dir: Path, format_name: str) -> Path:
        """Generate output file path for format."""
        workbook_name = report.workbook_name.replace(" ", "_").replace("/", "_")
        extensions = {
            "json": ".json",
            "markdown": ".md",
            "html": ".html",
            "pdf": ".pdf",
            "excel": ".xlsx",
            "csv": "",
        }

        extension = extensions.get(format_name, "")
        filename = f"{workbook_name}_report{extension}"
        return output_dir / filename
