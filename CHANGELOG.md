# Changelog

All notable changes are documented in this file.

## [1.0.0] - 2026-07-26

### Added

- Executive dashboard worksheet and professional Excel audit-report formatting.
- Finding intelligence with priority, recommendation, confidence, business impact, and correlation support.
- Executive assessment model for existing findings and optional report presentation.
- Declarative `RuleMetadata`, registry metadata access, and a read-only `RuleCatalog`.
- Report-only rule visibility through `include_in_report`; active missing-value detection remains excluded from generated reports.
- Standard-library lifecycle logging for the UI, analysis engine, and assessment engine.
- Package metadata, runtime dependency declaration, release documentation, QA evidence, and release certification records.

### Changed

- Application and package version are now `1.0.0`.
- Architecture and decision-flow documentation now reflects the current source layout and intelligence contracts.

### Deferred

- Full application-suite failures caused by the `MSISDN` versus `DIST_MSISDN` test-fixture mismatch.
- A representative, distributed benchmark workbook and automated benchmark execution.
- Streamlit orchestration of the optional correlation and executive-assessment stages.
