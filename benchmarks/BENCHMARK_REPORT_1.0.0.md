# Benchmark Report 1.0.0

Date: 2026-07-26

## Objective

Validate workbook loading, rule execution, report generation, total elapsed time, and peak memory on a representative Excel workbook.

## Status

Not executed for release certification. The repository does not contain a representative workbook, while the existing scripts reference a developer-local path:

```text
C:\Users\User\Documents\data_export_OM_03072026\Result - 1 2026-04-30 12-33-53.xlsx
```

The file was not available in the release environment. No timing or memory result is therefore reported as if it had been measured.

## Existing scripts

| Script | Intended measurement | Status |
|---|---|---|
| `benchmark_pandas.py` | Pandas workbook loading | Blocked by local workbook path |
| `benchmark_calamine.py` | Polars Calamine workbook loading | Blocked by local workbook path |
| `test_calamine.py` | Exploratory Pandas loading | Blocked by local workbook path; must not be collected as an application test |
| `benchmarks_excel_reader.py` | Release benchmark runner | Empty; no implementation to execute |

## Acceptance evidence

| Metric | Result |
|---|---|
| Workbook loading time | Not measured |
| Rule execution time | Not measured |
| Report generation time | Not measured |
| Total elapsed time | Not measured |
| Peak memory | Not measured |

## Deferred for V2

1. Add an approved, anonymized benchmark workbook or a documented deterministic fixture generator.
2. Add a parameterized benchmark runner that records timings and peak memory without modifying product behavior.
3. Define workload thresholds and a supported hardware baseline.
4. Keep exploratory benchmarks outside default pytest collection.
