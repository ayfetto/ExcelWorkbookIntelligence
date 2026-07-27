# Architecture

## Scope and boundaries

Excel Workbook Intelligence is a layered Excel audit platform. Each layer owns one responsibility and passes established values downstream. A downstream layer must not recalculate an upstream result.

```text
Excel upload
  -> TempFileManager
  -> ExcelLoader / ExcelDataSource
  -> WorkbookLoader
  -> WorkbookEngine / WorkbookProfiler / UnderstandEngine
  -> RuleEngine
  -> RuleResult and Finding
  -> CorrelationEngine
  -> ExecutiveAssessment
  -> ReportGenerator or reporting exporters
```

`main.py` currently orchestrates upload, workbook loading/profiling/understanding, rule execution, and `ReportGenerator`. Correlation and executive assessment are supported consumer inputs but are not yet wired into the Streamlit execution path.

## Acquisition and workbook understanding

| Component | Location | Responsibility |
|---|---|---|
| `TempFileManager` | `core/utils/temp_file_manager.py` | Stores and removes the uploaded temporary file. |
| `ExcelLoader` | `core/utils/excel_loader.py` | Owns physical Excel access, sheet metadata, and worksheet reads. |
| `ExcelDataSource` | `core/utils/data_source.py` | Obtains a worksheet `DataFrame` from the loader. |
| `WorkbookLoader` | `core/knowledge/workbook_loader.py` | Produces `Dict[str, pl.DataFrame]` from an already-open loader. |
| `WorkbookEngine` | `core/knowledge/workbook_engine.py` | Builds structural workbook metadata. |
| `WorkbookProfiler` | `understand/workbook_profiler.py` | Builds generic column statistics; it does not apply business rules. |
| `UnderstandEngine` | `understand/understand_engine.py` | Orchestrates understanding components over a knowledge model. |

## Rules and reporting

`RuleEngine` executes registered `Rule` objects against one worksheet at a time and returns `RuleEngineReport` values made of `RuleResult` values and errors. Rules own anomaly detection. The report generator owns presentation only.

Rule metadata is declarative:

| Component | Responsibility |
|---|---|
| `RuleMetadata` | Immutable rule identity, category, severity, ownership, recommendation, tags, and enablement data. |
| `govern.registry` | Resolves registered and active rules, including configured runtime values. |
| `RuleCatalog` | Read-only discovery and export interface over registered metadata. |
| `include_in_report` | Report visibility flag; a hidden rule remains active in analysis. |

`MissingValues` is active but intentionally excluded from generated reports through `include_in_report = False`.

## Finding intelligence

`RuleResult` can expose an immutable `Finding`. A finding includes a priority score and level, confidence, affected-record count, business impact, recommendation, metadata, and attached correlations.

`CorrelationEngine` enriches compatible findings using record keys, tags, and explicit links already present in their metadata. It returns enriched immutable finding values rather than changing detection results.

`ExecutiveAssessment.from_findings()` aggregates supplied findings into score, status, priorities, risks, actions, and correlated issues. Its values are consumer inputs for reporting. `ReportGenerator` displays a supplied executive assessment and never derives a second assessment itself.

## Additional platform pipelines

The `analyze`, `assessment`, `explain`, `decision`, and `reporting` packages are separate orchestration layers for the broader platform workflow. They use their own contexts, registries, repositories, and immutable core models. They remain distinct from the single-sheet rule execution path until a caller explicitly composes them.

## Operational behavior

`core.utils.logger.configure_logging()` configures standard-library logging only when the process has no existing root handlers. The Streamlit orchestration and analysis/assessment engines emit lifecycle logs; logging does not change data, scoring, rule results, or report content.

## Protected contracts

The following are production contracts and require explicit architecture approval before behavioral changes: `Rule`, `RuleEngine`, `RuleResult`, `RuleEngineReport`, `ExcelLoader`, `WorkbookProfiler`, `CorrelationEngine`, `ExecutiveAssessment`, and `ReportGenerator`.

New work must preserve these ownership boundaries. In particular, reports consume existing results, rules detect rather than summarize, and profilers observe rather than validate.
