"""Manipulation des lignes en mémoire : un dictionnaire de colonnes NumPy de même longueur."""

import numpy as np

Columns = dict[str, np.ndarray]

# Absence d'agent, de destinataire ou de marchand ; devient null à l'export.
NO_REFERENCE = -1

MICROSECONDS_PER_SECOND = 1_000_000
MICROSECONDS_PER_MINUTE = 60 * MICROSECONDS_PER_SECOND
MICROSECONDS_PER_HOUR = 60 * MICROSECONDS_PER_MINUTE
MICROSECONDS_PER_DAY = 24 * MICROSECONDS_PER_HOUR

MAX_FEE = 5_000


def compute_fees(types: np.ndarray, amount: np.ndarray) -> np.ndarray:
    """1 % arrondi au franc supérieur, plafonné ; gratuit pour dépôts et paiements marchands."""
    is_charged = np.isin(types, ["withdrawal", "transfer"])
    return np.where(is_charged, np.minimum((amount + 99) // 100, MAX_FEE), 0)


def concat_columns(parts: list[Columns]) -> Columns:
    return {name: np.concatenate([part[name] for part in parts]) for name in parts[0]}


def take_rows(columns: Columns, rows: np.ndarray) -> Columns:
    return {name: values[rows] for name, values in columns.items()}
