from workbook_intelligence.assess.validation_utils import (
    load_pandas,
    load_polars,
    normalize_value,
)

SAMPLES = [
    0,
    1,
    10,
    100,
    1000,
    10000,
    100000,
    500000,
    800000,
    1048573,
]

pdf = load_pandas()
pldf = load_polars()

print("=" * 60)
print("SAMPLE VALIDATION")
print("=" * 60)

for idx in SAMPLES:

    p = [
    normalize_value(v)
    for v in pdf.iloc[idx].tolist()
    ]

    q = [
    normalize_value(v)
    for v in pldf.row(idx)
]

    if p == q:

        print(f"✓ Row {idx}")

    else:

        print(f"❌ Row {idx}")

        for i, (a, b) in enumerate(zip(p, q)):

            if a != b:

                print(f"Column {pdf.columns[i]}")
                print(f"Pandas    : {repr(a)}")
                print(f"FastExcel : {repr(b)}")
                break