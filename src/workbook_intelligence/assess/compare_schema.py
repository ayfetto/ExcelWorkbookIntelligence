from workbook_intelligence.assess.validation_utils import load_polars

df = load_polars()

print("=" * 60)
print("SCHEMA")
print("=" * 60)

for name, dtype in zip(df.columns, df.dtypes):
    print(f"{name:<35} {dtype}")