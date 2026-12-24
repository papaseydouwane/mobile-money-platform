"""Écriture des fichiers Parquet, une partition par jour."""

import datetime as dt
import os
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from mobile_money.generator.config import GeneratorConfig
from mobile_money.generator.landing import fraud_labels_table, transactions_table
from mobile_money.generator.population import agents_table, customers_table


def write_day(config: GeneratorConfig, day: dt.date, output: Path) -> dict[str, int]:
    """Écrit les fichiers du jour et renvoie le nombre de lignes par jeu de données.

    `landing/` contient ce que l'opérateur livrerait. Les étiquettes de fraude restent dans
    `evaluation/`, pour ne jamais être chargées en bronze.
    """
    datasets = {
        "customers": (customers_table(config, day), output / "landing/customers"),
        "agents": (agents_table(config, day), output / "landing/agents"),
        "transactions": (transactions_table(config, day), output / "landing/transactions"),
        "fraud_labels": (fraud_labels_table(config, day), output / "evaluation/fraud_labels"),
    }
    partitions = {"fraud_labels": "occurred_date"}
    for name, (table, folder) in datasets.items():
        partition = f"{partitions.get(name, 'ingestion_date')}={day.isoformat()}"
        _write_atomically(table, folder / partition / "part-0000.parquet")
    return {name: table.num_rows for name, (table, _) in datasets.items()}


def _write_atomically(table: pa.Table, path: Path) -> None:
    """Écrit à côté puis renomme : un arrêt en cours de route ne laisse pas de fichier tronqué."""
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp")
    try:
        pq.write_table(table, temporary)
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)
