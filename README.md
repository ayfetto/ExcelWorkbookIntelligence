# Excel Workbook Intelligence

Version `1.0.0`

Excel Workbook Intelligence analyzes Excel workbooks, applies configurable data-quality and business rules, and produces audit-ready Excel reports. The Streamlit application is the supported interactive entry point.

## Installation

Requires Python 3.11 or later.

```powershell
python -m pip install .
```

For development and validation:

```powershell
python -m pip install ".[test]"
```

Optional capabilities are intentionally isolated:

```powershell
python -m pip install ".[benchmark]"
python -m pip install ".[export]"
```

`requirements.txt` provides the runtime dependency set for environments that do not install the package directly.

## Run

```powershell
python -m streamlit run main.py
```

Upload an `.xlsx`, `.xlsm`, or `.xls` workbook. The application loads the workbook, builds its structural profile, runs registered rules per worksheet, and offers `Audit_Report.xlsx` for download.

## Lifecycle

```text
Excel upload
	-> TempFileManager / ExcelLoader
	-> WorkbookLoader
	-> WorkbookEngine + WorkbookProfiler + UnderstandEngine
	-> RuleEngine
	-> RuleResult / Finding
	-> ReportGenerator
```

The analysis, assessment, explanation, decision, and reporting packages expose the platform workflow for programmatic integration. The current Streamlit path invokes workbook understanding, rules, and the Excel audit report; it does not yet orchestrate every optional intelligence stage in one UI transaction.

## Rule Intelligence

- `RuleMetadata` describes identifiers, ownership, category, severity, tags, and recommendations without changing rule algorithms.
- `RuleCatalog` exposes a read-only catalog from the registered rule metadata.
- `RuleResult` can carry a `Finding` with priority, confidence, recommendation, business impact, and correlations.
- `CorrelationEngine` links compatible findings using declared metadata.
- `ExecutiveAssessment` aggregates existing findings. Reporting consumes this value when supplied; it does not recalculate it.
- A rule can remain active while setting `include_in_report = False`; `MissingValues` uses this reporting-only visibility control.

## Configuration

The rule registry is in `src/workbook_intelligence/govern/registry.py`. Runtime rule configuration is YAML-driven where supported by the registry. The business rule catalogue is documented in [catalogue_business_rules.md](catalogue_business_rules.md).

Application metadata is in [config.py](config.py). Package metadata and dependency constraints are in [pyproject.toml](pyproject.toml).

## Logging

The application uses the standard-library logging configuration in `core.utils.logger`. The UI and orchestration engines log workbook lifecycle, rule execution, finding generation, assessment completion, and report generation. Logs are operational telemetry and do not alter analysis results.

## Tests

Run the application test suite from the repository root:

```powershell
$env:PYTHONPATH = "src"
python -m pytest tests
```

Focused release checks are listed in [docs/QA_REPORT_1.0.0.md](docs/QA_REPORT_1.0.0.md). Current known failures and acceptance limitations are documented there and in [docs/RELEASE_CERTIFICATION_1.0.0.md](docs/RELEASE_CERTIFICATION_1.0.0.md).

## Repository Layout

```text
app/                         Streamlit view components
src/workbook_intelligence/   Application and domain packages
	analyze/                   Finding production
	assessment/                Assessment orchestration
	core/                      Models, utilities, knowledge, reporting contracts
	decision/                  Decision rules
	explain/                   Explanation pipeline
	govern/                    Active rule implementations and registry
	reporting/                 Platform report exports
	understand/                Workbook profiling and understanding
tests/                       Application tests
benchmarks/                  Benchmark scripts and release evidence
docs/                        Architecture, flow, QA, and release documents
```

## Release Status

Version 1.0.0 is packaged and its focused RC02/RC03 regression suite is green. It is not certified as production-ready while the full application suite and representative benchmark remain blocked. See [docs/RELEASE_CERTIFICATION_1.0.0.md](docs/RELEASE_CERTIFICATION_1.0.0.md).
