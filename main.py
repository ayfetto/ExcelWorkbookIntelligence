import logging
import os
import sys
import time

import streamlit as st

# Ensure source-layout package imports work when running from the repository root.
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

from workbook_intelligence.understand.workbook_profiler import WorkbookProfiler
from workbook_intelligence.govern.registry import get_active_rules
from workbook_intelligence.core.utils.data_source import ExcelDataSource
from workbook_intelligence.core.utils.excel_loader import ExcelLoader
from workbook_intelligence.core.utils.report_generator import ReportGenerator
from workbook_intelligence.core.utils.rule_engine import RuleEngine
from workbook_intelligence.core.utils.rule_engine_report import RuleEngineReport
from workbook_intelligence.core.knowledge.workbook_knowledge_model import WorkbookKnowledgeModel
from workbook_intelligence.core.knowledge.workbook_loader import WorkbookLoader
from workbook_intelligence.core.knowledge.workbook_engine import WorkbookEngine
from workbook_intelligence.core.utils.logger import configure_logging
from workbook_intelligence.core.utils.temp_file_manager import TempFileManager
from workbook_intelligence.understand.understand_engine import UnderstandEngine

configure_logging()
logger = logging.getLogger(__name__)

st.set_page_config(
    page_title="Excel Anomaly Detector",
    layout="wide"
)

st.title("Excel Anomaly Detector")

# Initialisation de l'etat de session (persiste entre les reruns
# Streamlit, contrairement aux variables locales du script).
if "temp_manager" not in st.session_state:
    st.session_state.temp_manager = TempFileManager()

if "loader" not in st.session_state:
    st.session_state.loader = None

if "last_report" not in st.session_state:
    st.session_state.last_report = None

if "last_report_rows" not in st.session_state:
    st.session_state.last_report_rows = None

if "report_path" not in st.session_state:
    st.session_state.report_path = None

if "workbook_metadata" not in st.session_state:
    st.session_state.workbook_metadata = None

if "workbook_profile" not in st.session_state:
    st.session_state.workbook_profile = None

if "workbook_knowledge_model" not in st.session_state:
    st.session_state.workbook_knowledge_model = None

if "rule_visibility_map" not in st.session_state:
    st.session_state.rule_visibility_map = None

temp_manager: TempFileManager = st.session_state.temp_manager

uploaded_file = st.file_uploader(
    "Sélectionner un fichier Excel",
    type=["xlsx", "xlsm", "xls"]
)

if uploaded_file:

    # TempFileManager decide seul si c'est un nouveau fichier et
    # gere l'ecriture/suppression sur disque. main.py ne manipule
    # jamais directement de chemin de fichier temporaire.
    temp_path, is_new_file = temp_manager.register_upload(uploaded_file)
    logger.info("Workbook upload registered: %s", uploaded_file.name)

    if is_new_file:

        # Fermeture explicite de l'ancien classeur avant d'en ouvrir
        # un nouveau, pour ne pas accumuler de handles de fichiers.
        if st.session_state.loader is not None:
            st.session_state.loader.close()

        st.session_state.loader = ExcelLoader(str(temp_path))
        logger.info("Workbook loader initialized: %s", uploaded_file.name)

        # Nouveau fichier : le rapport d'analyse precedent ne
        # correspond plus a rien de valide.
        st.session_state.last_report = None
        st.session_state.last_report_rows = None
        st.session_state.report_path = None
        st.session_state.rule_visibility_map = None

    loader = st.session_state.loader

    sheets = loader.get_sheet_names()

    st.success(f"{len(sheets)} feuille(s) détectée(s)")

    if is_new_file:

        # Construction du Workbook logique : toutes les feuilles
        # sont chargees via l'API existante d'ExcelLoader /
        # ExcelDataSource, sans dependre d'une feuille selectionnee.
        workbook_sheets = WorkbookLoader.load(loader)

        workbook_profiler = WorkbookProfiler(workbook_sheets)
        st.session_state.workbook_profile = workbook_profiler.build_profile()
        logger.info("Workbook profiling completed: %s", uploaded_file.name)

        workbook_engine = WorkbookEngine(workbook_sheets)
        st.session_state.workbook_metadata = workbook_engine.build_metadata()

        workbook_knowledge_model = WorkbookKnowledgeModel.from_existing(
            metadata=st.session_state.workbook_metadata,
            profile=st.session_state.workbook_profile,
            file_name=uploaded_file.name,
        )

        st.session_state.workbook_knowledge_model = UnderstandEngine(
            workbook_knowledge_model
        ).run()
        logger.info("Workbook understanding completed: %s", uploaded_file.name)

    if (
        st.session_state.workbook_knowledge_model is None
        and st.session_state.workbook_metadata is not None
        and st.session_state.workbook_profile is not None
    ):
        workbook_knowledge_model = WorkbookKnowledgeModel.from_existing(
            metadata=st.session_state.workbook_metadata,
            profile=st.session_state.workbook_profile,
            file_name=uploaded_file.name,
        )
        st.session_state.workbook_knowledge_model = UnderstandEngine(
            workbook_knowledge_model
        ).run()

    workbook_metadata = st.session_state.workbook_metadata

    st.subheader("Résumé du Workbook")

    st.write(f"Nombre de feuilles : {len(workbook_metadata['sheet_names'])}")

    st.write(f"Nombre total de lignes : {workbook_metadata['total_rows']}")

    st.write("Nombre de colonnes par feuille :")
    for sheet_name in workbook_metadata["sheet_names"]:
        column_count = len(workbook_metadata["sheet_columns"][sheet_name])
        st.write(f"- {sheet_name} : {column_count} colonne(s)")

    st.write("Colonnes communes :")
    st.write(workbook_metadata["common_columns"])

    st.write("Colonnes spécifiques :")
    for sheet_name in workbook_metadata["sheet_names"]:
        st.write(f"- {sheet_name} : {workbook_metadata['specific_columns'][sheet_name]}")

    st.divider()

    st.subheader("Workbook details")

    st.write("### Feuilles chargées")
    for sheet_name in workbook_metadata["sheet_names"]:
        st.write(f"- {sheet_name}")

    if st.button("🚀 Analyze Workbook"):

        if len(sheets) == 0:
            st.error("Aucune feuille disponible pour analyser ce workbook.")
        else:
            with st.spinner("Chargement du workbook et exécution des règles…"):

                print("=" * 60)
                print("START ANALYSIS")

                t0 = time.perf_counter()

                print("1. Création ExcelDataSource")
                data_source = ExcelDataSource(loader)

                print("2. Initialisation RuleEngine")
                active_rules = get_active_rules()
                engine = RuleEngine(active_rules)
                logger.info("Rule execution started for %d active rules", len(active_rules))
                rule_visibility_map = {
                    rule.name: getattr(rule, "include_in_report", True)
                    for rule in active_rules
                }
                st.session_state.rule_visibility_map = rule_visibility_map

                workbook_results = []
                workbook_errors = []
                total_rows_analyzed = 0

                for sheet_name in sheets:
                    print(f"Lecture du DataFrame pour la feuille : {sheet_name}")
                    df = data_source.get_dataframe(sheet_name)

                    print(f"Nom du fichier : {uploaded_file.name}")
                    print(f"Taille : {uploaded_file.size / 1024 / 1024:.2f} MB")
                    print(f"Feuille : {sheet_name}")
                    print(f"Lignes : {df.height:,}")
                    print(f"Colonnes : {df.width}")
                    print(f"Lecture terminée : {time.perf_counter() - t0:.2f} s")

                    print("Ajout de _row_id")
                    indexed_df = df.with_row_index("_row_id")

                    print(f"Exécution des règles pour la feuille : {sheet_name}")
                    sheet_report = engine.run(indexed_df, sheet_name)
                    logger.info(
                        "Rule execution completed for %s: %d results, %d errors",
                        sheet_name,
                        len(sheet_report.results),
                        len(sheet_report.errors),
                    )

                    workbook_results.extend(sheet_report.results)
                    workbook_errors.extend(sheet_report.errors)
                    total_rows_analyzed += df.height

                report = RuleEngineReport(results=workbook_results, errors=workbook_errors)
                logger.info(
                    "Workbook rule execution completed: %d results, %d errors",
                    len(workbook_results),
                    len(workbook_errors),
                )

                print(f"RuleEngine terminé : {time.perf_counter() - t0:.2f} s")

            st.session_state.last_report = report
            st.session_state.last_report_rows = total_rows_analyzed
            st.session_state.report_path = None

    if st.session_state.last_report is not None:
        report = st.session_state.last_report

        st.subheader("Résumé de l'analyse")

        st.write(
            f"{report.success_count} règle(s) exécutée(s) avec succès, "
            f"{report.failure_count} en erreur — "
            f"{report.total_duration_ms:.1f} ms au total."
        )

        for result in report.results:
            st.write(
                f"**{result.rule_name}** ({result.severity.value}) : "
                f"{result.rows_count} anomalie(s) détectée(s) "
                f"({result.duration_ms:.1f} ms)"
            )

        if report.errors:
            st.error(f"{report.failure_count} règle(s) en erreur :")
            for err in report.errors:
                st.write(f"**{err.rule_name}** : {err.exception_type} — {err.message}")

        st.divider()

        if st.button("Générer le rapport d'audit"):
            generator = ReportGenerator()
            st.session_state.report_path = generator.generate(
                report=report,
                source_file_name=uploaded_file.name,
                analyzed_sheet="Workbook",
                total_rows_analyzed=st.session_state.last_report_rows,
                workbook_metadata=st.session_state.workbook_metadata,
                workbook_size_bytes=uploaded_file.size,
                rule_visibility_map=st.session_state.rule_visibility_map,
            )
            logger.info("Audit report generated: %s", st.session_state.report_path)

        if st.session_state.report_path is not None:
            with open(st.session_state.report_path, "rb") as f:
                report_bytes = f.read()

            st.download_button(
                label="Télécharger Audit_Report.xlsx",
                data=report_bytes,
                file_name="Audit_Report.xlsx",
                mime=(
                    "application/vnd.openxmlformats-officedocument"
                    ".spreadsheetml.sheet"
                ),
            )

else:

    # Si l'utilisateur retire le fichier uploade, on ferme le
    # classeur et on nettoie le fichier temporaire associe.
    if st.session_state.loader is not None:
        st.session_state.loader.close()
        st.session_state.loader = None

    st.session_state.workbook_metadata = None
    st.session_state.workbook_profile = None
    st.session_state.workbook_knowledge_model = None
    st.session_state.rule_visibility_map = None

    temp_manager.cleanup()
    logger.info("Temporary workbook resources cleaned up")