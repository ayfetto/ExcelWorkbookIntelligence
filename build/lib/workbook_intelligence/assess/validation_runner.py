import subprocess

tests = [
    "compare_schema.py",
    "compare_dimensions.py",
]

for test in tests:

    print()
    print("=" * 70)
    print(test)
    print("=" * 70)

    subprocess.run(
        ["python", test],
        check=True,
    )