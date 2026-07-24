from workbook_intelligence.assess.validation_utils import load_pandas
from workbook_intelligence.assess.validation_utils import load_polars

pdf = load_pandas()
pldf = load_polars()

print("=" * 60)
print("DIMENSIONS")
print("=" * 60)

print(len(pdf))
print(pldf.height)

print(len(pdf.columns))
print(pldf.width)

print(list(pdf.columns) == pldf.columns)