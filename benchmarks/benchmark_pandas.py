from pathlib import Path
import time

import pandas as pd

FILE = Path(r"C:\Users\User\Documents\data_export_OM_03072026\Result - 1 2026-04-30 12-33-53.xlsx")

print("=" * 60)
print("PANDAS BENCHMARK")
print("=" * 60)

t0 = time.perf_counter()

df = pd.read_excel(FILE, dtype=str)

elapsed = time.perf_counter() - t0

print(f"Lignes      : {len(df):,}")
print(f"Colonnes    : {len(df.columns)}")
print(f"Temps (sec) : {elapsed:.2f}")
print(f"Temps (min) : {elapsed / 60:.2f}")