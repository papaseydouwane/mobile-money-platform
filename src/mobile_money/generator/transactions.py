"""Transactions d'une journée, normales et frauduleuses, avant ajout des défauts."""

import datetime as dt
from functools import lru_cache

import numpy as np

from mobile_money.generator.config import GeneratorConfig, make_rng
from mobile_money.generator.fraud import fraud_columns
from mobile_money.generator.population import People, agents_on, customers_on
from mobile_money.generator.rows import (
    MICROSECONDS_PER_HOUR,
    NO_REFERENCE,
    Columns,
    compute_fees,
    concat_columns,
    take_rows,
)

TYPES = np.array(["deposit", "withdrawal", "transfer", "merchant_payment"], dtype=object)
TYPE_WEIGHTS = (0.30, 0.25, 0.30, 0.15)
MEDIAN_AMOUNTS = {
    "deposit": 15_000,
    "withdrawal": 12_000,
    "transfer": 8_000,
    "merchant_payment": 4_000,
}
MIN_AMOUNT = 100
MAX_AMOUNT = 2_000_000
AMOUNT_STEP = 100

# Activité par heure UTC : creuse la nuit, pic en fin de journée.
HOUR_WEIGHTS = np.array(
    [1, 0.5, 0.3, 0.2, 0.3, 1, 2, 4, 6, 7, 8, 8, 8, 7, 6, 6, 7, 9, 10, 10, 8, 6, 4, 2]
)


@lru_cache(maxsize=8)
def transactions_on(config: GeneratorConfig, day: dt.date) -> Columns:
    """Transactions survenues ce jour, triées par heure, numérotées, fraudes comprises."""
    customers = customers_on(config, day)
    agents = agents_on(config, day)

    fraud_count = round(config.transactions_per_day * config.fraud_rate)
    columns = concat_columns(
        [
            _normal_columns(
                make_rng(config, "transactions", day),
                config,
                customers,
                agents,
                config.transactions_per_day - fraud_count,
            ),
            fraud_columns(make_rng(config, "fraud", day), customers, agents, fraud_count),
        ]
    )
    # Numéroter après le tri évite que l'identifiant trahisse les fraudes.
    columns = take_rows(columns, np.argsort(columns["time_of_day"], kind="stable"))
    count = len(columns["amount"])
    columns["transaction_id"] = np.array(
        [f"TX-{day:%Y%m%d}-{i:07d}" for i in range(count)], dtype=object
    )
    midnight = np.datetime64(day, "us").astype(np.int64)
    columns["occurred_at"] = midnight + columns.pop("time_of_day")
    return columns


def _normal_columns(
    rng: np.random.Generator,
    config: GeneratorConfig,
    customers: People,
    agents: People,
    count: int,
) -> Columns:
    types = rng.choice(TYPES, size=count, p=TYPE_WEIGHTS)
    active = customers.active_indexes
    # Quelques clients très actifs, beaucoup d'occasionnels.
    activity = make_rng(config, "customer_activity").pareto(2.0, size=len(customers))[active] + 0.1
    customer = rng.choice(active, size=count, p=activity / activity.sum())

    is_cash = np.isin(types, ["deposit", "withdrawal"])
    is_transfer = types == "transfer"
    is_merchant = types == "merchant_payment"

    medians = np.array([MEDIAN_AMOUNTS[t] for t in types], dtype=np.float64)
    raw_amounts = medians * rng.lognormal(0.0, 1.0, size=count)
    steps = np.rint(raw_amounts / AMOUNT_STEP).astype(np.int64)
    amount = np.clip(steps * AMOUNT_STEP, MIN_AMOUNT, MAX_AMOUNT)

    hours = rng.choice(24, size=count, p=HOUR_WEIGHTS / HOUR_WEIGHTS.sum())
    time_of_day = hours * MICROSECONDS_PER_HOUR + rng.integers(0, MICROSECONDS_PER_HOUR, size=count)

    return {
        "transaction_type": types,
        "status": np.where(rng.random(count) < config.failed_rate, "failed", "success").astype(
            object
        ),
        "amount": amount,
        "fee": compute_fees(types, amount),
        "customer": customer,
        "agent": np.where(is_cash, _pick_agents(rng, customers, agents, customer), NO_REFERENCE),
        "recipient": np.where(is_transfer, _pick_recipients(rng, active, customer), NO_REFERENCE),
        "merchant": np.where(
            is_merchant, rng.integers(0, config.merchant_count, size=count), NO_REFERENCE
        ),
        "time_of_day": time_of_day,
        "fraud_scenario": np.full(count, "", dtype=object),
    }


def _pick_agents(
    rng: np.random.Generator, customers: People, agents: People, customer: np.ndarray
) -> np.ndarray:
    """Agent de la région du client dans 85 % des cas, n'importe quel agent actif sinon."""
    active = agents.active_indexes
    picked = rng.choice(active, size=len(customer))
    stays_local = rng.random(len(customer)) < 0.85
    customer_regions = customers.region[customer]
    for region in np.unique(agents.region[active]):
        rows = np.flatnonzero(stays_local & (customer_regions == region))
        picked[rows] = rng.choice(active[agents.region[active] == region], size=len(rows))
    return picked


def _pick_recipients(
    rng: np.random.Generator, active: np.ndarray, customer: np.ndarray
) -> np.ndarray:
    """Client actif différent de l'émetteur : on décale sa position d'au moins 1."""
    positions = np.searchsorted(active, customer)
    offsets = rng.integers(1, len(active), size=len(customer))
    return active[(positions + offsets) % len(active)]
