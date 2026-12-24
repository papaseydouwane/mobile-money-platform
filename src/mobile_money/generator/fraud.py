"""Injection de trois scénarios de fraude connus."""

import numpy as np

from mobile_money.generator.population import People
from mobile_money.generator.rows import (
    MICROSECONDS_PER_DAY,
    MICROSECONDS_PER_HOUR,
    MICROSECONDS_PER_MINUTE,
    NO_REFERENCE,
    Columns,
    compute_fees,
)

BURST = "burst"
RAPID_CASH_OUT = "rapid_cash_out"
UNUSUAL_AMOUNT = "unusual_amount"

BURST_SIZE = 8
BURST_WINDOW = 10 * MICROSECONDS_PER_MINUTE
CASH_OUT_WINDOW = 10 * MICROSECONDS_PER_MINUTE


def fraud_columns(
    rng: np.random.Generator, customers: People, agents: People, count: int
) -> Columns:
    """Produit exactement `count` lignes : environ 40 % rafales, 30 % dépôts-retraits, le reste
    en montants atypiques."""
    rows: list[tuple] = []
    for _ in range(int(count * 0.4) // BURST_SIZE):
        rows += _burst(rng, customers)
    for _ in range(int(count * 0.3) // 2):
        rows += _rapid_cash_out(rng, customers, agents)
    while len(rows) < count:
        rows.append(_unusual_amount(rng, customers))

    names = ("transaction_type", "amount", "customer", "agent", "recipient", "time_of_day",
             "fraud_scenario")  # fmt: skip
    text = {"transaction_type", "fraud_scenario"}
    columns = {
        name: np.array([row[i] for row in rows], dtype=object if name in text else np.int64)
        for i, name in enumerate(names)
    }
    columns["status"] = np.full(count, "success", dtype=object)
    columns["fee"] = compute_fees(columns["transaction_type"], columns["amount"])
    columns["merchant"] = np.full(count, NO_REFERENCE, dtype=np.int64)
    return columns


def _burst(rng: np.random.Generator, customers: People) -> list[tuple]:
    """Compte compromis vidé par une rafale de transferts vers des destinataires distincts."""
    sender, *recipients = rng.choice(customers.active_indexes, size=BURST_SIZE + 1, replace=False)
    start = rng.integers(0, MICROSECONDS_PER_DAY - BURST_WINDOW)
    times = start + rng.integers(0, BURST_WINDOW, size=BURST_SIZE)
    return [
        ("transfer", rng.integers(200, 1_000) * 100, sender, NO_REFERENCE, recipient, time, BURST)
        for recipient, time in zip(recipients, times, strict=True)
    ]


def _rapid_cash_out(rng: np.random.Generator, customers: People, agents: People) -> list[tuple]:
    """Dépôt aussitôt retiré chez un autre agent : schéma typique de blanchiment."""
    customer = rng.choice(customers.active_indexes)
    deposit_agent, withdrawal_agent = rng.choice(agents.active_indexes, size=2, replace=False)
    deposit = rng.integers(2_000, 10_000) * 100
    withdrawal = deposit * rng.integers(90, 99) // 100
    start = rng.integers(0, MICROSECONDS_PER_DAY - CASH_OUT_WINDOW)
    end = start + rng.integers(MICROSECONDS_PER_MINUTE, CASH_OUT_WINDOW)
    return [
        ("deposit", deposit, customer, deposit_agent, NO_REFERENCE, start, RAPID_CASH_OUT),
        ("withdrawal", withdrawal, customer, withdrawal_agent, NO_REFERENCE, end, RAPID_CASH_OUT),
    ]


def _unusual_amount(rng: np.random.Generator, customers: People) -> tuple:
    """Transfert proche du plafond, entre 1 h et 4 h du matin."""
    sender, recipient = rng.choice(customers.active_indexes, size=2, replace=False)
    amount = rng.integers(15_000, 20_001) * 100
    time = rng.integers(1 * MICROSECONDS_PER_HOUR, 4 * MICROSECONDS_PER_HOUR)
    return ("transfer", amount, sender, NO_REFERENCE, recipient, time, UNUSUAL_AMOUNT)
