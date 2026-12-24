import dataclasses
import datetime as dt
from collections import Counter

import pytest

from mobile_money.generator.landing import fraud_labels_table, transactions_table
from mobile_money.generator.population import agents_table, customers_table

CLEAN = {"duplicate_rate": 0, "late_rate": 0, "missing_agent_rate": 0}


@pytest.fixture(scope="module")
def delivered(config):
    """Lignes survenues le premier jour, retrouvées dans tous les fichiers où elles arrivent."""
    start = config.simulation_start
    rows = []
    for offset in range(config.max_late_days + 2):
        file_day = start + dt.timedelta(days=offset)
        for row in transactions_table(config, file_day).to_pylist():
            if row["occurred_at"].date() == start:
                rows.append({**row, "offset": offset})
    return rows


def test_every_transaction_is_eventually_delivered(config, delivered):
    assert len({row["transaction_id"] for row in delivered}) == config.transactions_per_day


def test_duplicate_rate_and_identical_copies(delivered):
    copies = {}
    for row in delivered:
        content = tuple(value for name, value in row.items() if name != "offset")
        copies.setdefault(row["transaction_id"], []).append((row["offset"], content))
    duplicated = [group for group in copies.values() if len(group) > 1]
    assert len(duplicated) == 10  # 0,5 % de 2 000
    assert all(len({content for _, content in group}) == 1 for group in duplicated)
    # Les deux cas existent : copie dans le même fichier et copie dans un fichier suivant.
    assert {group[1][0] - group[0][0] for group in duplicated} == {0, 1}


def test_late_rate(config, delivered):
    first_arrival = {}
    for row in delivered:
        first_arrival.setdefault(row["transaction_id"], row["offset"])
    late = [offset for offset in first_arrival.values() if offset > 0]
    assert len(late) == 20  # 1 % de 2 000
    assert max(late) <= config.max_late_days


def test_missing_agent_rate(delivered):
    agents = {
        row["transaction_id"]: row["agent_id"]
        for row in delivered
        if row["transaction_type"] in ("deposit", "withdrawal")
    }
    assert Counter(agents.values())[None] == round(len(agents) * 0.005) > 0


def test_clean_file_has_no_defect(config, day):
    rows = transactions_table(dataclasses.replace(config, **CLEAN), day).to_pylist()
    assert len({row["transaction_id"] for row in rows}) == len(rows) == 2_000
    assert {row["occurred_at"].date() for row in rows} == {day}
    assert all(
        row["agent_id"] for row in rows if row["transaction_type"] in ("deposit", "withdrawal")
    )


def test_foreign_keys_exist(config, day):
    transactions = transactions_table(config, day)
    transactions.validate(full=True)
    customers = set(customers_table(config, day)["customer_id"].to_pylist())
    agents = set(agents_table(config, day)["agent_id"].to_pylist())
    assert set(transactions["customer_id"].to_pylist()) <= customers
    assert set(transactions["recipient_customer_id"].to_pylist()) - {None} <= customers
    assert set(transactions["agent_id"].to_pylist()) - {None} <= agents


def test_fraud_labels_point_to_real_transactions(config, delivered):
    labels = fraud_labels_table(config, config.simulation_start)
    assert labels.num_rows == 10  # 0,5 % de 2 000
    ids = set(labels["transaction_id"].to_pylist())
    assert ids <= {row["transaction_id"] for row in delivered}
