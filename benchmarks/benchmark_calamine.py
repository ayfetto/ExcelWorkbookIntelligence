from pathlib import Path
import time

import polars as pl

FILE = Path(r"C:\Users\User\Documents\data_export_OM_03072026\Result - 1 2026-04-30 12-33-53.xlsx")

print("=" * 60)
print("CALAMINE BENCHMARK")
print("=" * 60)

assert FILE.exists(), f"Fichier introuvable : {FILE}"

t0 = time.perf_counter()

df = pl.read_excel(
    FILE,
    engine="calamine",
)

elapsed = time.perf_counter() - t0

print()
print("Lecture terminée")
print(f"Lignes      : {df.height:,}")
print(f"Colonnes    : {df.width}")
print(f"Temps (sec) : {elapsed:.2f}")
print(f"Temps (min) : {elapsed / 60:.2f}")