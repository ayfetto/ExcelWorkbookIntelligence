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
from typing import List

import polars as pl
import xlsxwriter

from config import APP_NAME, APP_VERSION
from workbook_intelligence.core.utils.rule_engine_report import RuleEngineReport
from workbook_intelligence.core.utils.rule_result import RuleResult
from workbook_intelligence.reporting.worksheet_naming import WorksheetNameAllocator

_PARALLEL_PREP_MIN_RULES = 4


class _PreparedRuleSheet:
    def __init__(
        self,
        result: RuleResult,
        severity_value: str,
        execution_datetime_str: str,
    ) -> None:
        self.result = result
        self.severity_value = severity_value
        self.execution_datetime_str = execution_datetime_str


class _PreparedReportPayload:
    def __init__(
        self,
        generation_datetime_str: str,
        total_anomalies: int,
        readme_rule_rows: list[tuple[str, str, str]],
        summary_rule_rows: list[tuple[str, str, int]],
        statistics_rows: list[tuple[str, str, int, float, float]],
        execution_success_rows: list[tuple[str, str, str, float, str]],
        execution_error_rows: list[tuple[str, str, str, float, str]],
        prepared_rule_sheets: list[_PreparedRuleSheet],
    ) -> None:
        self.generation_datetime_str = generation_datetime_str
        self.total_anomalies = total_anomalies
        self.readme_rule_rows = readme_rule_rows
        self.summary_rule_rows = summary_rule_rows
        self.statistics_rows = statistics_rows
        self.execution_success_rows = execution_success_rows
        self.execution_error_rows = execution_error_rows
        self.prepared_rule_sheets = prepared_rule_sheets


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

    # -----------------------------------------

    def generate(
        self,
        report: RuleEngineReport,
        source_file_name: str,
        analyzed_sheet: str,
        total_rows_analyzed: int,
        output_filename: str = "Audit_Report.xlsx",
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

        Returns:
            Chemin du fichier Audit_Report.xlsx genere.
        """
        payload = self._prepare_report_payload(
            report=report,
            total_rows_analyzed=total_rows_analyzed,
        )

        output_path = self.output_dir / output_filename

        workbook = xlsxwriter.Workbook(
            str(output_path), {"constant_memory": True}
        )

        formats = {
            "title": workbook.add_format({"bold": True, "font_size": 14}),
            "label": workbook.add_format({"bold": True}),
            "header": workbook.add_format(
                {"bold": True, "bg_color": "#DDEBF7", "border": 1}
            ),
        }

        try:
            worksheet_names = WorksheetNameAllocator()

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
        row = self._write_key_value_lines(ws, info_lines, row, formats["label"])

        row += 1
        ws.write(row, 0, "Règles exécutées", formats["label"])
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
                formats["label"],
            )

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
        ws.set_column(0, 1, 35)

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
        row = self._write_key_value_lines(ws, summary_lines, row, formats["label"])

        row += 1
        ws.write(row, 0, "Détail par règle", formats["label"])
        row += 1
        ws.write_row(
            row, 0, ["Règle", "Sévérité", "Anomalies"], formats["header"]
        )
        row += 1

        for summary_row in payload.summary_rule_rows:
            ws.write_row(row, 0, summary_row)
            row += 1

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
        row = self._write_key_value_lines(ws, header_lines, row, formats["label"])

        row += 1

        if result.rows_count == 0:
            ws.write(row, 0, "Aucune anomalie détectée pour cette règle.")
            return

        row = self._write_dataframe(ws, result.dataframe, row, formats["header"])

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
            ws.write_row(row, 0, statistics_row)
            row += 1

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
            ws.write_row(row, 0, execution_row)
            row += 1

        for execution_row in payload.execution_error_rows:
            ws.write_row(row, 0, execution_row)
            row += 1

    # -----------------------------------------

    def _prepare_report_payload(
        self,
        report: RuleEngineReport,
        total_rows_analyzed: int,
    ) -> _PreparedReportPayload:
        generation_datetime_str = datetime.now(timezone.utc).strftime(
            "%Y-%m-%d %H:%M:%S UTC"
        )

        prepared_rule_sheets = self._prepare_rule_sheets(report.results)
        total_anomalies = sum(r.result.rows_count for r in prepared_rule_sheets)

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
            for e in report.errors
        ]

        return _PreparedReportPayload(
            generation_datetime_str=generation_datetime_str,
            total_anomalies=total_anomalies,
            readme_rule_rows=readme_rule_rows,
            summary_rule_rows=summary_rule_rows,
            statistics_rows=statistics_rows,
            execution_success_rows=execution_success_rows,
            execution_error_rows=execution_error_rows,
            prepared_rule_sheets=prepared_rule_sheets,
        )

    def _prepare_rule_sheets(
        self,
        results: list[RuleResult],
    ) -> list[_PreparedRuleSheet]:
        if len(results) < _PARALLEL_PREP_MIN_RULES:
            return [self._prepare_rule_sheet(result) for result in results]

        max_workers = min(len(results), max(1, os.cpu_count() or 1))
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            return list(executor.map(self._prepare_rule_sheet, results))

    @staticmethod
    def _prepare_rule_sheet(result: RuleResult) -> _PreparedRuleSheet:
        return _PreparedRuleSheet(
            result=result,
            severity_value=result.severity.value,
            execution_datetime_str=result.execution_datetime.strftime(
                "%Y-%m-%d %H:%M:%S UTC"
            ),
        )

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

    # -----------------------------------------

    def _write_dataframe(
        self, worksheet, df: pl.DataFrame, start_row: int, header_format
    ) -> int:
        """
        Ecrit un DataFrame Polars sur une feuille, a partir de
        start_row : ligne d'en-tete puis donnees, ligne par ligne
        (compatible constant_memory : jamais de retour en arriere).

        Returns:
            Index de la premiere ligne libre apres l'ecriture.
        """
        worksheet.write_row(start_row, 0, df.columns, header_format)
        row = start_row + 1

        for data_row in df.iter_rows(named=False):
            worksheet.write_row(row, 0, data_row)
            row += 1

        return row