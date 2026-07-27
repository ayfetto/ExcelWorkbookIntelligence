from pathlib import Path

import pandas as pd
import polars as pl

FILE = Path(
    r"C:\Users\User\Documents\data_export_OM_03072026\Result - 1 2026-04-30 12-33-53.xlsx"
)


def normalize_value(value):
    """
    Normalise les valeurs pour une comparaison métier.
    """

    if value is None:
        return ""

    value = str(value).strip()

    # Toutes les représentations de valeur vide
    if value.lower() in {
        "",
        "nan",
        "nat",
        "none",
        "null",
        "<na>",
        "na",
    }:
        return ""

    # Uniformiser les dates
    if value.endswith(" 00:00:00"):
        value = value[:-9]

    return value


def load_pandas():
    print("Loading Pandas...")

    return pd.read_excel(
        FILE,
        dtype=str,
        keep_default_na=False,
    )


def load_polars():
    print("Loading FastExcel...")

    return pl.read_excel(
        FILE,
        engine="calamine",
    )