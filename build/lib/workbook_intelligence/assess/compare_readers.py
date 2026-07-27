from pathlib import Path

import pandas as pd
import polars as pl

FILE = Path(
    r"C:\Users\User\Documents\data_export_OM_03072026\Result - 1 2026-04-30 12-33-53.xlsx"
)

assert FILE.exists(), "Fichier introuvable"

print("=" * 70)
print("LECTURE PANDAS")
print("=" * 70)

pdf = pd.read_excel(FILE, dtype=str)

print()

print("=" * 70)
print("LECTURE FASTEXCEL")
print("=" * 70)

pldf = pl.read_excel(
    FILE,
    engine="calamine"
)

print()
print("=" * 70)
print("SCHEMA FASTEXCEL")
print("=" * 70)

for name, dtype in zip(pldf.columns, pldf.dtypes):
    print(f"{name} -> {dtype}")

print()

print("=" * 70)
print("COMPARAISON")
print("=" * 70)

print(f"Pandas rows      : {len(pdf):,}")
print(f"FastExcel rows   : {pldf.height:,}")

print()

print(f"Pandas columns   : {len(pdf.columns)}")
print(f"FastExcel cols   : {pldf.width}")

print()

print("Colonnes identiques :", list(pdf.columns) == pldf.columns)
print()
print("=" * 70)
print("NULL VALUES")
print("=" * 70)

all_ok = True

for col in pdf.columns:

    pandas_nulls = pdf[col].isna().sum()

    polars_nulls = pldf[col].null_count()

    if pandas_nulls != polars_nulls:

        all_ok = False

        print(
            f"❌ {col} : "
            f"Pandas={pandas_nulls} "
            f"FastExcel={polars_nulls}"
        )

if all_ok:
    print("✅ Toutes les colonnes ont le même nombre de valeurs NULL")