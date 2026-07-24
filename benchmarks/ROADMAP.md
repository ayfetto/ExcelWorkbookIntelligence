# Excel Anomaly Detector Roadmap

## Sprint 0 - Core Engine ✅

Status: DONE

- [x] Excel Loader
- [x] Rule Engine
- [x] Registry
- [x] Report Generator
- [x] Valid Records
- [x] Streamlit UI
- [x] 10 Data Quality Rules
- [x] 40+ Unit Tests
- [x] Performance benchmark:
    - 1,048,574 rows
    - 83 columns
    - Rule Engine ≈ 9 sec

---

## Sprint 1 - Performance Layer 🚧

Goal:
Reduce Excel loading time from 43 minutes to less than 5 minutes.

Tasks

- [ ] Benchmark Pandas
- [ ] Benchmark Calamine
- [ ] Benchmark DuckDB
- [ ] Select fastest reader
- [ ] Replace current ExcelLoader
- [ ] Regression tests

---

## Sprint 2 - Data Ingestion

- [ ] Automatic Parquet conversion
- [ ] Cache converted files
- [ ] SHA256 fingerprint
- [ ] Lazy loading

---

## Sprint 3 - User Experience

- [ ] Progress bar
- [ ] Live logs
- [ ] Estimated remaining time
- [ ] Cancel analysis

---

## Sprint 4 - Dashboard

- [ ] KPIs
- [ ] Charts
- [ ] Statistics
- [ ] Export

---

## Sprint 5 - AI Assistant

- [ ] Explain anomalies
- [ ] Data Quality Score
- [ ] Executive Summary