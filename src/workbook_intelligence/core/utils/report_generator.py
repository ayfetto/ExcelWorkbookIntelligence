"""
report_generator.py
----------------------------------------
Generation du rapport d'audit Excel
Excel Anomaly Detector

Consomme un RuleEngineReport (contrat deja valide) et produit un
classeur Audit_Report.xlsx avec une feuille par regle, une feuille
Summary, une feuille Statistics et une feuille Execution_Log.

Utilise XlsxWriter en mode constant_memory=True : ecriture
sequentielle sur disque, sans garder tout le classeur en RAM. Chaque
feuille doit donc etre ecrite entierement, ligne par ligne, dans
l'ordre, avant de passer a la suivante.
"""

from datetime import datetime, timezone
from concurrent.futures import ThreadPoolExecutor
import os
from pathlib import Path
from typing import Any, Dict, List, Optional

import polars as pl
import xlsxwriter

from config import APP_NAME, APP_VERSION
from workbook_intelligence.core.assessments.executive_assessment import ExecutiveAssessment
from workbook_intelligence.core.utils.rule_engine_report import RuleEngineReport
from workbook_intelligence.core.utils.rule_result import RuleResult
from workbook_intelligence.reporting.worksheet_naming import WorksheetNameAllocator

#: Colonnes strictement internes a ne jamais afficher dans le rapport
#: livre a l'utilisateur. Liste explicite (pas un filtre par prefixe
#: "_") : les colonnes informatives ajoutees par certaines regles
#: (_missing_columns, future _approval_issue, etc.) restent visibles
#: par defaut - seul ce qui est explicitement liste ici est masque.
HIDDEN_TECHNICAL_COLUMNS = {"_row_id"}
_PARALLEL_PREP_MIN_RULES = 4


class _PreparedRuleSheet:
    def __init__(
        self,
        result: RuleResult,
        severity_value: str,
        execution_datetime_str: str,
        visible_df: pl.DataFrame,
    ) -> None:
        self.result = result
        self.severity_value = severity_value
        self.execution_datetime_str = execution_datetime_str
        self.visible_df = visible_df


class _PreparedReportPayload:
    def __init__(
        self,
        generation_datetime_str: str,
        execution_duration_ms: float,
        workbook_size_bytes: Optional[int],
        workbook_metadata: Optional[Dict[str, Any]],
        total_anomalies: int,
        rules_executed: int,
        rules_passed: int,
        rules_with_findings: int,
        rules_failed: int,
        readme_rule_rows: list[tuple[str, str, str]],
        summary_rule_rows: list[tuple[str, str, int]],
        statistics_rows: list[tuple[str, str, int, float, float]],
        execution_success_rows: list[tuple[str, str, str, float, str]],
        execution_error_rows: list[tuple[str, str, str, float, str]],
        prepared_rule_sheets: list[_PreparedRuleSheet],
        valid_records_visible_df: Optional[pl.DataFrame],
        dashboard_sections: list[tuple[str, list[tuple[str, object]]]],
        overall_status: str,
        overall_status_level: str,
        executive_assessment: Optional[ExecutiveAssessment],
    ) -> None:
        self.generation_datetime_str = generation_datetime_str
        self.execution_duration_ms = execution_duration_ms
        self.workbook_size_bytes = workbook_size_bytes
        self.workbook_metadata = workbook_metadata
        self.total_anomalies = total_anomalies
        self.rules_executed = rules_executed
        self.rules_passed = rules_passed
        self.rules_with_findings = rules_with_findings
        self.rules_failed = rules_failed
        self.readme_rule_rows = readme_rule_rows
        self.summary_rule_rows = summary_rule_rows
        self.statistics_rows = statistics_rows
        self.execution_success_rows = execution_success_rows
        self.execution_error_rows = execution_error_rows
        self.prepared_rule_sheets = prepared_rule_sheets
        self.valid_records_visible_df = valid_records_visible_df
        self.dashboard_sections = dashboard_sections
        self.overall_status = overall_status
        self.overall_status_level = overall_status_level
        self.executive_assessment = executive_assessment


class ReportGenerator:
    """
    Genere le rapport d'audit Excel a partir d'un RuleEngineReport.

    Ne connait aucun detail specifique a une regle : ne manipule que
    le contrat RuleResult / RuleEngineReport, deja valide. Les
    informations qui ne font pas partie de ce contrat (nombre total
    de lignes analysees) sont passees explicitement a generate(),
    plutot que d'etre ajoutees au contrat.
    """

    def __init__(self, output_dir: str = "reports") -> None:
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    @staticmethod
    def _create_formats(workbook) -> Dict[str, object]:
        base_font = "Calibri"

        def make_format(properties: Dict[str, object]):
            properties = {"font_name": base_font, **properties}
            return workbook.add_format(properties)

        return {
            "title": make_format(
                {
                    "bold": True,
                    "font_size": 18,
                    "font_color": "#FFFFFF",
                    "bg_color": "#1F4E78",
                    "align": "center",
                    "valign": "vcenter",
                    "border": 1,
                }
            ),
            "subtitle": make_format(
                {
                    "italic": True,
                    "font_size": 11,
                    "font_color": "#44546A",
                    "align": "center",
                    "valign": "vcenter",
                }
            ),
            "section": make_format(
                {
                    "bold": True,
                    "font_size": 11,
                    "font_color": "#FFFFFF",
                    "bg_color": "#385D8A",
                    "border": 1,
                    "align": "left",
                    "valign": "vcenter",
                }
            ),
            "header": make_format(
                {
                    "bold": True,
                    "bg_color": "#D9EAF7",
                    "border": 1,
                    "align": "center",
                    "valign": "vcenter",
                }
            ),
            "label_even": make_format(
                {
                    "border": 1,
                    "bg_color": "#F7FBFF",
                    "align": "left",
                    "valign": "vcenter",
                }
            ),
            "label_odd": make_format(
                {
                    "border": 1,
                    "bg_color": "#FFFFFF",
                    "align": "left",
                    "valign": "vcenter",
                }
            ),
            "value_even": make_format(
                {
                    "border": 1,
                    "bg_color": "#F7FBFF",
                    "align": "left",
                    "valign": "vcenter",
                }
            ),
            "value_odd": make_format(
                {
                    "border": 1,
                    "bg_color": "#FFFFFF",
                    "align": "left",
                    "valign": "vcenter",
                }
            ),
            "text_even": make_format(
                {
                    "border": 1,
                    "bg_color": "#F7FBFF",
                    "align": "left",
                    "valign": "vcenter",
                }
            ),
            "text_odd": make_format(
                {
                    "border": 1,
                    "bg_color": "#FFFFFF",
                    "align": "left",
                    "valign": "vcenter",
                }
            ),
            "number_even": make_format(
                {
                    "border": 1,
                    "bg_color": "#F7FBFF",
                    "align": "right",
                    "valign": "vcenter",
                }
            ),
            "number_odd": make_format(
                {
                    "border": 1,
                    "bg_color": "#FFFFFF",
                    "align": "right",
                    "valign": "vcenter",
                }
            ),
            "critical": make_format(
                {
                    "bold": True,
                    "font_color": "#8B1E1E",
                    "bg_color": "#FDE9E7",
                    "border": 1,
                    "align": "center",
                    "valign": "vcenter",
                }
            ),
            "high": make_format(
                {
                    "bold": True,
                    "font_color": "#8A4B00",
                    "bg_color": "#FFF4E5",
                    "border": 1,
                    "align": "center",
                    "valign": "vcenter",
                }
            ),
            "medium": make_format(
                {
                    "bold": True,
                    "font_color": "#8A6D00",
                    "bg_color": "#FFF9E5",
                    "border": 1,
                    "align": "center",
                    "valign": "vcenter",
                }
            ),
            "low": make_format(
                {
                    "bold": True,
                    "font_color": "#1F5AA6",
                    "bg_color": "#EAF2FF",
                    "border": 1,
                    "align": "center",
                    "valign": "vcenter",
                }
            ),
            "info": make_format(
                {
                    "bold": True,
                    "font_color": "#5C6B73",
                    "bg_color": "#EEF2F5",
                    "border": 1,
                    "align": "center",
                    "valign": "vcenter",
                }
            ),
        }

    @staticmethod
    def _apply_common_worksheet_style(worksheet) -> None:
        worksheet.set_margins(0.35, 0.35, 0.45, 0.45)
        worksheet.set_default_row(18)
        worksheet.hide_gridlines(2)

    @staticmethod
    def _severity_format(formats, value: object):
        severity = str(value)
        return {
            "Critical": formats["critical"],
            "High": formats["high"],
            "Medium": formats["medium"],
            "Low": formats["low"],
            "Info": formats["info"],
        }.get(severity, formats["text_odd"])

    @staticmethod
    def _cell_format(formats, value: object, row_index: int, role: str = "text"):
        if role == "severity":
            return ReportGenerator._severity_format(formats, value)

        if isinstance(value, bool):
            return formats["number_even"] if row_index % 2 == 0 else formats["number_odd"]

        if isinstance(value, (int, float)):
            return formats["number_even"] if row_index % 2 == 0 else formats["number_odd"]

        return formats["text_even"] if row_index % 2 == 0 else formats["text_odd"]

    @staticmethod
    def _display_len(value: object) -> int:
        return len(str(value if value is not None else ""))

    @staticmethod
    def _set_column_widths_from_rows(
        worksheet,
        rows: list[tuple[object, ...]],
        min_width: int = 10,
        max_width: int = 60,
    ) -> None:
        if not rows:
            return

        column_count = max(len(row) for row in rows)
        widths = [0] * column_count

        for row in rows:
            for col_index, value in enumerate(row):
                widths[col_index] = max(widths[col_index], ReportGenerator._display_len(value))

        for col_index, width in enumerate(widths):
            worksheet.set_column(col_index, col_index, min(max(width + 2, min_width), max_width))

    # -----------------------------------------

    def generate(
        self,
        report: RuleEngineReport,
        source_file_name: str,
        analyzed_sheet: str,
        total_rows_analyzed: int,
        output_filename: str = "Audit_Report.xlsx",
        valid_records: Optional[pl.DataFrame] = None,
        workbook_metadata: Optional[Dict[str, Any]] = None,
        workbook_size_bytes: Optional[int] = None,
        rule_visibility_map: Optional[Dict[str, bool]] = None,
        executive_assessment: Optional[ExecutiveAssessment] = None,
    ) -> Path:
        """
        Genere le classeur d'audit complet.

        Args:
            report: Resultat de RuleEngine.run().
            source_file_name: Nom du fichier Excel analyse (pour la
                feuille Summary).
            analyzed_sheet: Nom de la feuille source analysee.
            total_rows_analyzed: Nombre total de lignes de la feuille
                source, fourni par l'appelant (pas stocke dans
                RuleEngineReport).
            output_filename: Nom du fichier de sortie.
            valid_records: DataFrame des enregistrements valides
                (deja calcule par ValidRecordsBuilder), optionnel. Si
                fourni, ajoute la feuille Valid_Records au rapport.

        Returns:
            Chemin du fichier Audit_Report.xlsx genere.
        """
        payload = self._prepare_report_payload(
            report=report,
            source_file_name=source_file_name,
            total_rows_analyzed=total_rows_analyzed,
            valid_records=valid_records,
            workbook_metadata=workbook_metadata,
            workbook_size_bytes=workbook_size_bytes,
            rule_visibility_map=rule_visibility_map,
            executive_assessment=executive_assessment,
        )

        output_path = self.output_dir / output_filename

        workbook = xlsxwriter.Workbook(
            str(output_path), {"constant_memory": True}
        )

        formats = self._create_formats(workbook)

        try:
            worksheet_names = WorksheetNameAllocator()

            self._write_executive_summary_sheet(
                workbook,
                formats,
                worksheet_names,
                source_file_name,
                analyzed_sheet,
                total_rows_analyzed,
                payload,
            )

            if payload.executive_assessment is not None:
                self._write_executive_assessment_sheet(
                    workbook,
                    formats,
                    worksheet_names,
                    payload.executive_assessment,
                )

            self._write_readme_sheet(
                workbook,
                formats,
                worksheet_names,
                source_file_name,
                analyzed_sheet,
                total_rows_analyzed,
                payload,
            )

            self._write_summary_sheet(
                workbook,
                formats,
                worksheet_names,
                source_file_name,
                analyzed_sheet,
                total_rows_analyzed,
                payload,
            )

            if valid_records is not None:
                self._write_valid_records_sheet(
                    workbook,
                    formats,
                    worksheet_names,
                    payload.valid_records_visible_df,
                )

            for prepared_rule in payload.prepared_rule_sheets:
                self._write_rule_sheet(
                    workbook,
                    formats,
                    worksheet_names,
                    prepared_rule,
                )

            self._write_statistics_sheet(
                workbook,
                formats,
                worksheet_names,
                payload,
            )

            self._write_execution_log_sheet(
                workbook, formats, worksheet_names, payload
            )

        finally:
            workbook.close()

        return output_path

    # -----------------------------------------

    def _write_executive_summary_sheet(
        self,
        workbook,
        formats,
        worksheet_names: WorksheetNameAllocator,
        source_file_name: str,
        analyzed_sheet: str,
        total_rows_analyzed: int,
        payload: _PreparedReportPayload,
    ) -> None:
        """Create the landing page for the audit workbook."""
        ws = workbook.add_worksheet(worksheet_names.next_name("Executive_Summary"))
        self._apply_common_worksheet_style(ws)
        ws.freeze_panes(1, 0)
        ws.autofilter(0, 0, 14, 1)

        label_width, value_width = self._estimate_dashboard_widths(payload)
        ws.set_column(0, 0, label_width)
        ws.set_column(1, 1, value_width)

        title_format = formats["title"]
        subtitle_format = formats["subtitle"]
        section_format = formats["section"]
        status_formats = {
            "GOOD": formats["info"],
            "WARNING": formats["high"],
            "CRITICAL": formats["critical"],
        }
        label_formats = [formats["label_even"], formats["label_odd"]]
        value_formats = [formats["value_even"], formats["value_odd"]]

        row = 0
        ws.merge_range(row, 0, row, 1, "EXCEL WORKBOOK INTELLIGENCE", title_format)
        row += 1
        ws.merge_range(row, 0, row, 1, "Audit Report", subtitle_format)
        row += 2

        for section_title, section_rows in payload.dashboard_sections:
            ws.merge_range(row, 0, row, 1, section_title, section_format)
            row += 1

            for index, (label, value) in enumerate(section_rows):
                row_format_index = index % 2
                ws.write(row, 0, label, label_formats[row_format_index])
                if section_title == "Overall Status":
                        ws.write(row, 1, value, status_formats[payload.overall_status_level])
                else:
                    ws.write(row, 1, value, value_formats[row_format_index])
                row += 1

            row += 1

    def _write_executive_assessment_sheet(
        self,
        workbook,
        formats,
        worksheet_names: WorksheetNameAllocator,
        executive_assessment: ExecutiveAssessment,
    ) -> None:
        """Write the supplied ExecutiveAssessment without recalculating it."""
        ws = workbook.add_worksheet(worksheet_names.next_name("Executive Assessment"))
        self._apply_common_worksheet_style(ws)
        ws.set_column(0, 0, 28)
        ws.set_column(1, 1, 70)
        ws.freeze_panes(1, 0)

        row = 0
        ws.merge_range(row, 0, row, 1, "Executive Assessment", formats["title"])
        row += 2

        overview_rows = [
            ("Health Score", f"{executive_assessment.health_score:.2f}/100"),
            ("Overall Status", executive_assessment.overall_status),
            ("Total Findings", executive_assessment.total_findings),
            ("Correlated Findings", executive_assessment.correlated_finding_count),
            ("Summary", executive_assessment.summary),
            ("Details", executive_assessment.details),
        ]
        row = self._write_assessment_section(
            ws, row, "Assessment Overview", overview_rows, formats
        )
        row = self._write_assessment_section(
            ws,
            row,
            "Top Priorities",
            [(f"Priority {index}", value) for index, value in enumerate(executive_assessment.top_priorities, 1)],
            formats,
        )
        row = self._write_assessment_section(
            ws,
            row,
            "Key Risks",
            [(f"Risk {index}", value) for index, value in enumerate(executive_assessment.key_risks, 1)],
            formats,
        )
        row = self._write_assessment_section(
            ws,
            row,
            "Recommended Actions",
            [(f"Action {index}", value) for index, value in enumerate(executive_assessment.recommended_actions, 1)],
            formats,
        )
        self._write_assessment_section(
            ws,
            row,
            "Correlated Issues",
            [(f"Issue {index}", value) for index, value in enumerate(executive_assessment.correlated_issues, 1)],
            formats,
        )

    @staticmethod
    def _write_assessment_section(
        worksheet,
        start_row: int,
        title: str,
        rows: list[tuple[str, object]],
        formats,
    ) -> int:
        worksheet.merge_range(start_row, 0, start_row, 1, title, formats["section"])
        row = start_row + 1
        if not rows:
            worksheet.write(row, 0, "No items available.", formats["text_even"])
            return row + 2

        for index, (label, value) in enumerate(rows):
            row_format = "even" if index % 2 == 0 else "odd"
            worksheet.write(row, 0, label, formats[f"label_{row_format}"])
            worksheet.write(row, 1, value, formats[f"value_{row_format}"])
            row += 1
        return row + 1

    def _write_readme_sheet(
        self,
        workbook,
        formats,
        worksheet_names: WorksheetNameAllocator,
        source_file_name: str,
        analyzed_sheet: str,
        total_rows_analyzed: int,
        payload: _PreparedReportPayload,
    ) -> None:
        """
        Feuille d'auto-documentation du rapport (README/About), en
        premiere position dans le classeur. Sert de point d'entree
        pour un auditeur qui ouvre le fichier sans contexte prealable.
        """
        ws = workbook.add_worksheet(worksheet_names.next_name("README"))
        self._apply_common_worksheet_style(ws)
        ws.set_column(0, 0, 30)
        ws.set_column(1, 1, 60)

        row = 0
        ws.write(row, 0, APP_NAME, formats["title"])
        row += 2

        info_lines = [
            ("Version", APP_VERSION),
            (
                "Date/heure d'exécution",
                payload.generation_datetime_str,
            ),
            ("Fichier analysé", source_file_name),
            ("Feuille analysée", analyzed_sheet),
            ("Nombre total de lignes analysées", total_rows_analyzed),
        ]
        row = self._write_key_value_lines(ws, info_lines, row, formats["label_even"])

        row += 1
        ws.write(row, 0, "Règles exécutées", formats["label_even"])
        row += 1
        ws.write_row(
            row, 0, ["Règle", "Sévérité", "Description"], formats["header"]
        )
        row += 1

        for readme_row in payload.readme_rule_rows:
            ws.write_row(row, 0, readme_row)
            row += 1

        if payload.execution_error_rows:
            row += 1
            ws.write(
                row,
                0,
                f"{len(payload.execution_error_rows)} règle(s) n'ont pas pu être exécutées "
                "(voir Execution_Log).",
                formats["label_even"],
            )

        width_rows = [
            ("Version", APP_VERSION),
            ("Date/heure d'exécution", payload.generation_datetime_str),
            ("Fichier analysé", source_file_name),
            ("Feuille analysée", analyzed_sheet),
            ("Nombre total de lignes analysées", total_rows_analyzed),
        ] + payload.readme_rule_rows
        self._set_column_widths_from_rows(ws, width_rows)

    # -----------------------------------------

    def _write_valid_records_sheet(
        self,
        workbook,
        formats,
        worksheet_names: WorksheetNameAllocator,
        valid_records_visible_df: Optional[pl.DataFrame],
    ) -> None:
        """
        Feuille listant les enregistrements ne presentant aucune
        anomalie detectee par les regles executees (deja calcules par
        ValidRecordsBuilder, transmis tels quels).
        """
        ws = workbook.add_worksheet(worksheet_names.next_name("Valid_Records"))
        self._apply_common_worksheet_style(ws)

        row = 0
        ws.write(row, 0, "Nombre d'enregistrements valides", formats["label_even"])
        assert valid_records_visible_df is not None
        ws.write(row, 1, valid_records_visible_df.height)
        row += 2

        if valid_records_visible_df.height == 0:
            ws.write(row, 0, "Aucun enregistrement valide pour cette analyse.")
            return

        self._write_dataframe(ws, valid_records_visible_df, row, formats)

    # -----------------------------------------

    def _write_summary_sheet(
        self,
        workbook,
        formats,
        worksheet_names: WorksheetNameAllocator,
        source_file_name: str,
        analyzed_sheet: str,
        total_rows_analyzed: int,
        payload: _PreparedReportPayload,
    ) -> None:
        """Feuille de synthese generale du rapport."""
        ws = workbook.add_worksheet(worksheet_names.next_name("Summary"))
        self._apply_common_worksheet_style(ws)
        ws.set_column(0, 1, 35)
        ws.freeze_panes(1, 0)

        row = 0
        ws.write(row, 0, "Audit Report — Excel Anomaly Detector", formats["title"])
        row += 2

        summary_lines = [
            ("Fichier analyse", source_file_name),
            ("Feuille analysee", analyzed_sheet),
            ("Lignes analysees", total_rows_analyzed),
            (
                "Date de generation",
                payload.generation_datetime_str,
            ),
            ("Règles exécutées avec succès", len(payload.execution_success_rows)),
            ("Règles en erreur", len(payload.execution_error_rows)),
            (
                "Total anomalies détectées",
                payload.total_anomalies,
            ),
        ]
        row = self._write_key_value_lines(ws, summary_lines, row, formats["label_even"])

        row += 1
        ws.write(row, 0, "Détail par règle", formats["label_even"])
        row += 1
        ws.write_row(row, 0, ["Règle", "Sévérité", "Anomalies"], formats["header"])
        row += 1

        for summary_row in payload.summary_rule_rows:
            ws.write_row(row, 0, summary_row, formats["text_even"] if row % 2 == 0 else formats["text_odd"])
            row += 1

        width_rows = [
            ("Fichier analyse", source_file_name),
            ("Feuille analysee", analyzed_sheet),
            ("Lignes analysees", total_rows_analyzed),
            ("Date de generation", payload.generation_datetime_str),
            ("Règles exécutées avec succès", len(payload.execution_success_rows)),
            ("Règles en erreur", len(payload.execution_error_rows)),
            ("Total anomalies détectées", payload.total_anomalies),
            ("Règle", "Sévérité", "Anomalies"),
        ] + payload.summary_rule_rows
        self._set_column_widths_from_rows(ws, width_rows)

    # -----------------------------------------

    def _write_rule_sheet(
        self,
        workbook,
        formats,
        worksheet_names: WorksheetNameAllocator,
        prepared_rule: _PreparedRuleSheet,
    ) -> None:
        """
        Feuille dediee a une regle : resume auto-documente
        (regle/severite/description/nombre d'anomalies) puis les
        lignes completes concernees.
        """
        result = prepared_rule.result
        sheet_name = worksheet_names.next_name(result.rule_name)
        ws = workbook.add_worksheet(sheet_name)
        self._apply_common_worksheet_style(ws)

        row = 0
        header_lines = [
            ("Règle", result.rule_name),
            ("Sévérité", result.severity.value),
            ("Description", result.description),
            ("Nombre d'anomalies", result.rows_count),
            (
                "Date d'exécution",
                prepared_rule.execution_datetime_str,
            ),
        ]
        header_lines.extend(self._finding_header_lines(result))
        row = self._write_key_value_lines(ws, header_lines, row, formats["label_even"])

        row += 1

        if result.rows_count == 0:
            ws.write(row, 0, "Aucune anomalie détectée pour cette règle.")
            return

        row = self._write_dataframe(
            ws,
            prepared_rule.visible_df,
            row,
            formats,
        )

    # -----------------------------------------

    def _write_statistics_sheet(
        self,
        workbook,
        formats,
        worksheet_names: WorksheetNameAllocator,
        payload: _PreparedReportPayload,
    ) -> None:
        """Feuille de statistiques agregees par regle."""
        ws = workbook.add_worksheet(worksheet_names.next_name("Statistics"))
        self._apply_common_worksheet_style(ws)
        ws.freeze_panes(1, 0)
        ws.autofilter(0, 0, max(len(payload.statistics_rows), 1), 4)

        headers = [
            "Règle",
            "Sévérité",
            "Anomalies",
            "% des lignes analysées",
            "Durée (ms)",
        ]
        ws.write_row(0, 0, headers, formats["header"])

        row = 1
        for statistics_row in payload.statistics_rows:
            for col_index, value in enumerate(statistics_row):
                if col_index in (2, 3, 4):
                    cell_format = formats["number_even"] if row % 2 == 0 else formats["number_odd"]
                elif col_index == 1:
                    cell_format = self._severity_format(formats, value)
                else:
                    cell_format = formats["text_even"] if row % 2 == 0 else formats["text_odd"]
                ws.write(row, col_index, value, cell_format)
            row += 1

            self._set_column_widths_from_rows(ws, [tuple(headers)] + payload.statistics_rows)

    # -----------------------------------------

    def _write_execution_log_sheet(
        self,
        workbook,
        formats,
        worksheet_names: WorksheetNameAllocator,
        payload: _PreparedReportPayload,
    ) -> None:
        """
        Feuille unique regroupant succes et echecs d'execution,
        pour une lecture chronologique complete par un auditeur.
        """
        ws = workbook.add_worksheet(worksheet_names.next_name("Execution_Log"))
        self._apply_common_worksheet_style(ws)
        ws.freeze_panes(1, 0)
        ws.autofilter(0, 0, max(len(payload.execution_success_rows) + len(payload.execution_error_rows), 1), 4)

        headers = [
            "Statut",
            "Règle",
            "Détail",
            "Durée (ms)",
            "Horodatage (UTC)",
        ]
        ws.write_row(0, 0, headers, formats["header"])

        row = 1
        for execution_row in payload.execution_success_rows:
            for col_index, value in enumerate(execution_row):
                cell_format = formats["text_even"] if row % 2 == 0 else formats["text_odd"]
                if col_index == 3:
                    cell_format = formats["number_even"] if row % 2 == 0 else formats["number_odd"]
                ws.write(row, col_index, value, cell_format)
            row += 1

        for execution_row in payload.execution_error_rows:
            for col_index, value in enumerate(execution_row):
                cell_format = formats["text_even"] if row % 2 == 0 else formats["text_odd"]
                if col_index == 3:
                    cell_format = formats["number_even"] if row % 2 == 0 else formats["number_odd"]
                ws.write(row, col_index, value, cell_format)
            row += 1

        execution_rows = payload.execution_success_rows + payload.execution_error_rows
        self._set_column_widths_from_rows(ws, [tuple(headers)] + execution_rows)

    # -----------------------------------------

    def _prepare_report_payload(
        self,
        report: RuleEngineReport,
        source_file_name: str,
        total_rows_analyzed: int,
        valid_records: Optional[pl.DataFrame],
        workbook_metadata: Optional[Dict[str, Any]],
        workbook_size_bytes: Optional[int],
        rule_visibility_map: Optional[Dict[str, bool]],
        executive_assessment: Optional[ExecutiveAssessment],
    ) -> _PreparedReportPayload:
        generation_datetime_str = datetime.now(timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S UTC"
        )

        report_results = self._filter_report_results(report.results, rule_visibility_map)
        report_errors = self._filter_report_errors(report.errors, rule_visibility_map)
        prepared_rule_sheets = self._prepare_rule_sheets(report_results)
        total_anomalies = sum(r.result.rows_count for r in prepared_rule_sheets)

        visible_rules_with_findings = [r for r in report_results if r.rows_count > 0]
        rules_executed = len(report_results) + len(report_errors)
        rules_with_findings = len(visible_rules_with_findings)
        rules_failed = len(report_errors)
        rules_passed = max(rules_executed - rules_with_findings - rules_failed, 0)

        highest_severity = self._highest_severity_value(visible_rules_with_findings)
        overall_status, overall_status_level = self._resolve_overall_status(highest_severity)
        if executive_assessment is not None:
            overall_status = executive_assessment.overall_status

        readme_rule_rows = [
            (r.result.rule_name, r.severity_value, r.result.description)
            for r in prepared_rule_sheets
        ]
        summary_rule_rows = [
            (r.result.rule_name, r.severity_value, r.result.rows_count)
            for r in prepared_rule_sheets
        ]
        statistics_rows = [
            (
                r.result.rule_name,
                r.severity_value,
                r.result.rows_count,
                round(
                    (r.result.rows_count / total_rows_analyzed * 100)
                    if total_rows_analyzed > 0
                    else 0.0,
                    2,
                ),
                round(r.result.duration_ms, 2),
            )
            for r in prepared_rule_sheets
        ]
        execution_success_rows = [
            (
                "SUCCESS",
                r.result.rule_name,
                f"{r.result.rows_count} anomalie(s) détectée(s)",
                round(r.result.duration_ms, 2),
                r.result.execution_datetime.strftime("%Y-%m-%d %H:%M:%S"),
            )
            for r in prepared_rule_sheets
        ]
        execution_error_rows = [
            (
                "ERROR",
                e.rule_name,
                f"{e.exception_type} : {e.message}",
                round(e.duration_ms, 2),
                e.execution_datetime.strftime("%Y-%m-%d %H:%M:%S"),
            )
            for e in report_errors
        ]

        dashboard_sections = self._build_dashboard_sections(
            source_file_name=source_file_name,
            generation_datetime_str=generation_datetime_str,
            execution_duration_ms=report.total_duration_ms,
            workbook_metadata=workbook_metadata,
            workbook_size_bytes=workbook_size_bytes,
            total_rows_analyzed=total_rows_analyzed,
            rules_executed=rules_executed,
            rules_passed=rules_passed,
            rules_with_findings=rules_with_findings,
            rules_failed=rules_failed,
            total_anomalies=total_anomalies,
            visible_rules_with_findings=visible_rules_with_findings,
            overall_status=overall_status,
            executive_assessment=executive_assessment,
        )

        valid_records_visible_df = (
            self._drop_hidden_technical_columns(valid_records)
            if valid_records is not None
            else None
        )

        return _PreparedReportPayload(
            generation_datetime_str=generation_datetime_str,
            execution_duration_ms=report.total_duration_ms,
            workbook_size_bytes=workbook_size_bytes,
            workbook_metadata=workbook_metadata,
            total_anomalies=total_anomalies,
            rules_executed=rules_executed,
            rules_passed=rules_passed,
            rules_with_findings=rules_with_findings,
            rules_failed=rules_failed,
            readme_rule_rows=readme_rule_rows,
            summary_rule_rows=summary_rule_rows,
            statistics_rows=statistics_rows,
            execution_success_rows=execution_success_rows,
            execution_error_rows=execution_error_rows,
            prepared_rule_sheets=prepared_rule_sheets,
            valid_records_visible_df=valid_records_visible_df,
            dashboard_sections=dashboard_sections,
            overall_status=overall_status,
            overall_status_level=overall_status_level,
            executive_assessment=executive_assessment,
        )

    @staticmethod
    def _filter_report_results(
        results: list[RuleResult],
        rule_visibility_map: Optional[Dict[str, bool]] = None,
    ) -> list[RuleResult]:
        """Keep only results explicitly visible in exported reports."""
        visible_results = []
        for result in results:
            include_in_report = getattr(result, "include_in_report", True)
            if rule_visibility_map is not None:
                include_in_report = rule_visibility_map.get(
                    result.rule_name,
                    include_in_report,
                )
            if include_in_report:
                visible_results.append(result)
        return visible_results

    @staticmethod
    def _filter_report_errors(
        errors,
        rule_visibility_map: Optional[Dict[str, bool]] = None,
    ):
        if rule_visibility_map is None:
            return list(errors)
        return [
            error
            for error in errors
            if rule_visibility_map.get(error.rule_name, True)
        ]

    @staticmethod
    def _highest_severity_value(results: list[RuleResult]) -> Optional[str]:
        if not results:
            return None
        highest_result = max(results, key=lambda result: result.severity.level)
        return highest_result.severity.value

    @staticmethod
    def _resolve_overall_status(highest_severity_value: Optional[str]) -> tuple[str, str]:
        if highest_severity_value == "Critical":
            return "CRITICAL", "CRITICAL"
        if highest_severity_value in {"High", "Medium"}:
            return "WARNING", "WARNING"
        return "GOOD", "GOOD"

    @staticmethod
    def _build_dashboard_sections(
        source_file_name: str,
        generation_datetime_str: str,
        execution_duration_ms: float,
        workbook_metadata: Optional[Dict[str, Any]],
        workbook_size_bytes: Optional[int],
        total_rows_analyzed: int,
        rules_executed: int,
        rules_passed: int,
        rules_with_findings: int,
        rules_failed: int,
        total_anomalies: int,
        visible_rules_with_findings: list[RuleResult],
        overall_status: str,
        executive_assessment: Optional[ExecutiveAssessment],
    ) -> list[tuple[str, list[tuple[str, object]]]]:
        sheet_names = (workbook_metadata or {}).get("sheet_names", [])
        sheet_columns = (workbook_metadata or {}).get("sheet_columns", {})
        unique_columns = []
        seen_columns = set()
        for columns in sheet_columns.values() if isinstance(sheet_columns, dict) else []:
            for column in columns:
                if column not in seen_columns:
                    seen_columns.add(column)
                    unique_columns.append(column)

        severity_breakdown = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0, "Info": 0}
        for result in visible_rules_with_findings:
            severity_breakdown[result.severity.value] = severity_breakdown.get(result.severity.value, 0) + 1

        sections = [
            (
                "General Information",
                [
                    ("Workbook Name", source_file_name),
                    ("Generation Date", generation_datetime_str),
                    ("Execution Duration", ReportGenerator._format_duration(execution_duration_ms)),
                    ("Workbook Size", ReportGenerator._format_file_size(workbook_size_bytes)),
                    ("Number of Worksheets", len(sheet_names)),
                    ("Rows Analyzed", total_rows_analyzed),
                    ("Columns Analyzed", len(unique_columns)),
                ],
            ),
            (
                "Execution Summary",
                [
                    ("Rules Executed", rules_executed),
                    ("Rules Passed", rules_passed),
                    ("Rules With Findings", rules_with_findings),
                    ("Rules Failed", rules_failed),
                ],
            ),
            (
                "Severity Summary",
                [
                    ("Critical", severity_breakdown["Critical"]),
                    ("High", severity_breakdown["High"]),
                    ("Medium", severity_breakdown["Medium"]),
                    ("Low", severity_breakdown["Low"]),
                    ("Info", severity_breakdown["Info"]),
                ],
            ),
            (
                "Anomaly Summary",
                [("Total Findings", total_anomalies)],
            ),
            (
                "Overall Status",
                [("Status", overall_status)],
            ),
        ]

        if executive_assessment is not None:
            sections.extend(
                [
                    (
                        "Executive Assessment",
                        [
                            ("Health Score", f"{executive_assessment.health_score:.2f}/100"),
                            ("Overall Status", executive_assessment.overall_status),
                        ],
                    ),
                    (
                        "Top Priorities",
                        [
                            (f"Priority {index}", value)
                            for index, value in enumerate(executive_assessment.top_priorities, 1)
                        ],
                    ),
                    (
                        "Key Risks",
                        [
                            (f"Risk {index}", value)
                            for index, value in enumerate(executive_assessment.key_risks, 1)
                        ],
                    ),
                    (
                        "Recommended Actions",
                        [
                            (f"Action {index}", value)
                            for index, value in enumerate(executive_assessment.recommended_actions, 1)
                        ],
                    ),
                    (
                        "Correlated Issues",
                        [
                            (f"Issue {index}", value)
                            for index, value in enumerate(executive_assessment.correlated_issues, 1)
                        ],
                    ),
                ]
            )

        return sections

    @staticmethod
    def _format_duration(duration_ms: float) -> str:
        if duration_ms >= 1000:
            return f"{duration_ms / 1000:.2f} s"
        return f"{duration_ms:.2f} ms"

    @staticmethod
    def _format_file_size(size_bytes: Optional[int]) -> str:
        if size_bytes is None:
            return "Unavailable"
        if size_bytes >= 1024 * 1024:
            return f"{size_bytes / (1024 * 1024):.2f} MB"
        if size_bytes >= 1024:
            return f"{size_bytes / 1024:.2f} KB"
        return f"{size_bytes} B"

    @staticmethod
    def _estimate_dashboard_widths(payload: _PreparedReportPayload) -> tuple[int, int]:
        labels = []
        values = []
        for _, rows in payload.dashboard_sections:
            for label, value in rows:
                labels.append(str(label))
                values.append(str(value))
        label_width = min(max([len("Executive_Summary")] + [len(text) for text in labels]) + 4, 34)
        value_width = min(max([len(payload.overall_status)] + [len(text) for text in values]) + 4, 56)
        return label_width, value_width

    def _prepare_rule_sheets(
        self,
        results: list[RuleResult],
    ) -> list[_PreparedRuleSheet]:
        if len(results) < _PARALLEL_PREP_MIN_RULES:
            return [self._prepare_rule_sheet(result) for result in results]

        max_workers = min(len(results), max(1, os.cpu_count() or 1))
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            return list(executor.map(self._prepare_rule_sheet, results))

    def _prepare_rule_sheet(self, result: RuleResult) -> _PreparedRuleSheet:
        return _PreparedRuleSheet(
            result=result,
            severity_value=result.severity.value,
            execution_datetime_str=result.execution_datetime.strftime(
                "%Y-%m-%d %H:%M:%S UTC"
            ),
            visible_df=self._drop_hidden_technical_columns(result.dataframe),
        )

    @staticmethod
    def _finding_header_lines(result: RuleResult) -> list[tuple[str, object]]:
        """Return reportable intelligence fields already present on a Finding."""
        finding = getattr(result, "finding", None)
        if finding is None:
            return []

        lines = []
        priority = getattr(finding, "priority_level", None) or getattr(
            finding, "priority", None
        )
        if isinstance(priority, str) and priority.strip():
            lines.append(("Finding Priority", priority.strip()))

        priority_score = getattr(finding, "priority_score", None)
        if isinstance(priority_score, (int, float)):
            lines.append(("Priority Score", f"{priority_score:.2f}/100"))

        recommendation = getattr(finding, "recommendation", None)
        if isinstance(recommendation, str) and recommendation.strip():
            lines.append(("Recommendation", recommendation.strip()))

        confidence = getattr(finding, "confidence", None)
        if isinstance(confidence, (int, float)):
            lines.append(("Confidence", f"{confidence:.0%}"))

        correlations = getattr(finding, "correlations", ())
        if correlations:
            formatted_correlations = []
            for correlation in correlations:
                title = getattr(correlation, "target_title", "")
                score = getattr(correlation, "correlation_score", None)
                if not title:
                    continue
                if isinstance(score, (int, float)):
                    formatted_correlations.append(f"{title} ({score:.2f}/100)")
                else:
                    formatted_correlations.append(str(title))
            if formatted_correlations:
                lines.append(("Finding Correlations", "; ".join(formatted_correlations)))

        return lines

    @staticmethod
    def _write_key_value_lines(
        worksheet,
        lines: list[tuple[str, object]],
        start_row: int,
        label_format,
    ) -> int:
        row = start_row
        for label, value in lines:
            worksheet.write(row, 0, label, label_format)
            worksheet.write(row, 1, value)
            row += 1
        return row

    @staticmethod
    def _drop_hidden_technical_columns(df: pl.DataFrame) -> pl.DataFrame:
        visible_columns = [
            c for c in df.columns if c not in HIDDEN_TECHNICAL_COLUMNS
        ]
        return df.select(visible_columns)

    # -----------------------------------------

    def _write_dataframe(
        self, worksheet, df: pl.DataFrame, start_row: int, formats
    ) -> int:
        """
        Ecrit un DataFrame Polars sur une feuille, a partir de
        start_row : ligne d'en-tete puis donnees, ligne par ligne
        (compatible constant_memory : jamais de retour en arriere).

        Les colonnes listees dans HIDDEN_TECHNICAL_COLUMNS (ex:
        _row_id) sont retirees avant l'ecriture : ce sont des
        identifiants internes a l'orchestration, sans valeur pour
        l'utilisateur du rapport. Les autres colonnes ajoutees par
        les regles (_missing_columns, etc.) restent visibles.

        Returns:
            Index de la premiere ligne libre apres l'ecriture.
        """
        worksheet.write_row(start_row, 0, df.columns, formats["header"])
        row = start_row + 1
        widths = [self._display_len(col_name) for col_name in df.columns]

        severity_indexes = {
            index
            for index, col_name in enumerate(df.columns)
            if col_name.lower() == "sévérité" or col_name.lower() == "severity"
        }

        for data_row in df.iter_rows(named=False):
            for col_index, value in enumerate(data_row):
                role = "severity" if col_index in severity_indexes else "text"
                cell_format = self._cell_format(formats, value, row, role=role)
                worksheet.write(row, col_index, value, cell_format)
                widths[col_index] = max(widths[col_index], self._display_len(value))
            row += 1

        worksheet.autofilter(start_row, 0, max(row - 1, start_row), max(len(df.columns) - 1, 0))
        worksheet.freeze_panes(start_row + 1, 0)
        for col_index, width in enumerate(widths):
            worksheet.set_column(col_index, col_index, min(max(width + 2, 10), 60))

        return row