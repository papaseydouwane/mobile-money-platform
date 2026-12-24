"""Fichiers tels que reçus : ajout des retards, des doublons et des valeurs manquantes."""

import datetime as dt
from functools import lru_cache

import numpy as np
import pyarrow as pa

from mobile_money.generator import schemas
from mobile_money.generator.config import GeneratorConfig, make_rng
from mobile_money.generator.population import agent_id, customer_id, merchant_id
from mobile_money.generator.rows import NO_REFERENCE, Columns, concat_columns, take_rows
from mobile_money.generator.transactions import transactions_on


@lru_cache(maxsize=8)
def _deliveries(config: GeneratorConfig, day: dt.date) -> tuple[Columns, np.ndarray]:
    """Lignes survenues ce jour, copies comprises, et leur retard de livraison en jours."""
    rng = make_rng(config, "defects", day)
    columns = dict(transactions_on(config, day))
    count = len(columns["amount"])

    with_agent = np.flatnonzero(columns["agent"] != NO_REFERENCE)
    missing = _sample(rng, with_agent, config.missing_agent_rate)
    columns["agent"] = columns["agent"].copy()
    columns["agent"][missing] = NO_REFERENCE

    all_rows = np.arange(count)
    delays = np.zeros(count, dtype=np.int64)
    late = _sample(rng, all_rows, config.late_rate)
    delays[late] = rng.integers(1, config.max_late_days + 1, size=len(late))

    # Une copie arrive dans le même fichier ou le lendemain : la déduplication devra donc
    # aussi fonctionner d'un fichier à l'autre.
    duplicated = _sample(rng, all_rows, config.duplicate_rate)
    copy_delays = delays[duplicated] + rng.integers(0, 2, size=len(duplicated))

    rows = np.concatenate([all_rows, duplicated])
    return take_rows(columns, rows), np.concatenate([delays, copy_delays])


def _sample(rng: np.random.Generator, rows: np.ndarray, rate: float) -> np.ndarray:
    return rng.choice(rows, size=round(len(rows) * rate), replace=False)


def transactions_table(config: GeneratorConfig, day: dt.date) -> pa.Table:
    """Contenu du fichier livré ce jour : lignes du jour et retardataires des jours précédents."""
    parts = []
    for delay in range(config.max_late_days + 2):
        origin = day - dt.timedelta(days=delay)
        if origin < config.simulation_start:
            break
        columns, delays = _deliveries(config, origin)
        parts.append(take_rows(columns, np.flatnonzero(delays == delay)))
    if not parts:
        raise ValueError(f"{day} précède le début de la simulation ({config.simulation_start})")
    columns = concat_columns(parts)
    order = make_rng(config, "file_order", day).permutation(len(columns["amount"]))
    columns = take_rows(columns, order)

    def references(name: str, formatter) -> list[str | None]:
        return [None if i == NO_REFERENCE else formatter(i) for i in columns[name].tolist()]

    return pa.table(
        {
            "transaction_id": columns["transaction_id"],
            "transaction_type": columns["transaction_type"],
            "status": columns["status"],
            "amount_xof": columns["amount"],
            "fee_xof": columns["fee"],
            "customer_id": references("customer", customer_id),
            "agent_id": references("agent", agent_id),
            "recipient_customer_id": references("recipient", customer_id),
            "merchant_id": references("merchant", merchant_id),
            "occurred_at": pa.array(columns["occurred_at"]).cast(schemas.UTC_TIMESTAMP),
        },
        schema=schemas.TRANSACTIONS,
    )


def fraud_labels_table(config: GeneratorConfig, day: dt.date) -> pa.Table:
    """Vérité terrain des fraudes survenues ce jour."""
    columns = transactions_on(config, day)
    frauds = take_rows(columns, np.flatnonzero(columns["fraud_scenario"] != ""))
    return pa.table(
        {
            "transaction_id": frauds["transaction_id"],
            "fraud_scenario": frauds["fraud_scenario"],
        },
        schema=schemas.FRAUD_LABELS,
    )
