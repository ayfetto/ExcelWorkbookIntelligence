"""
base_exporter.py
----------------------------------------
Abstract base class for report exporters.
Excel Workbook Intelligence Platform
"""

from abc import ABC, abstractmethod
from pathlib import Path

from workbook_intelligence.core.report.report import Report


class BaseExporter(ABC):
    """
    Abstract base class defining the exporter contract.

    Every exporter inherits from BaseExporter.

    Responsibilities:
    - Define public export(...) method
    - Isolate format-specific logic in _export()
    """

    def export(self, report: Report, output_path: Path) -> None:
        """
        Export report to specified format.

        Args:
            report: Report object to export.
            output_path: Path where exported file will be written.

        Raises:
            ValueError: If output path is invalid.
            IOError: If file write fails.
        """
        if not output_path:
            raise ValueError("Output path cannot be None or empty")

        self._export(report, output_path)

    @abstractmethod
    def _export(self, report: Report, output_path: Path) -> None:
        """
        Protected abstract method for format-specific export logic.

        Subclasses override _export() to implement their export format.

        Args:
            report: Report object to export.
            output_path: Path where exported file will be written.
        """
        pass

    @staticmethod
    def _format_datetime(dt) -> str:
        """Format datetime for reports."""
        return dt.strftime("%Y-%m-%d %H:%M:%S")

    @staticmethod
    def _format_score(score: float) -> str:
        """Format score for display."""
        return f"{score:.1f}/100"
