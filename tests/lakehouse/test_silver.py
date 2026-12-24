import datetime as dt

import pytest

from mobile_money.lakehouse import silver, tables

DAY = dt.date(2026, 11, 2)
NOON = dt.datetime(2026, 11, 2, 12, tzinfo=dt.UTC)


def _schema(table):
    return ", ".join(f"{name} {type_.split()[0]}" for name, type_ in table.columns.items())


def _source(row, day=DAY):
    return {
        "ingestion_date": day,
        "_source_file": f"f/{day}",
        "_source_row": row,
        "_ingested_at": NOON,
    }


def _transaction(row=0, day=DAY, **changes):
    return {
        "transaction_id": "TX-1",
        "transaction_type": "deposit",
        "status": "success",
        "amount_xof": 1_000,
        "fee_xof": 0,
        "customer_id": "CUS-1",
        "agent_id": "AGT-1",
        "recipient_customer_id": None,
        "merchant_id": None,
        "occurred_at": NOON,
        **_source(row, day),
        **changes,
    }


def _person(table, row, day, **values):
    base = {name: None for name in table.columns}
    return {**base, "snapshot_date": day, **_source(row, day), **values}


@pytest.fixture
def frame(spark):
    def build(table, rows):
        data = [tuple(row[name] for name in table.columns) for row in rows]
        return spark.createDataFrame(data, _schema(table))

    return build


# Une ligne invalide par règle, traitées ensemble pour ne lancer Spark qu'une fois.
INVALID = {
    "missing_transaction_id": {"transaction_id": None},
    "missing_customer_id": {"customer_id": None},
    "unknown_type": {"transaction_type": "loan"},
    "unknown_status": {"status": None},
    "invalid_amount": {"amount_xof": -500},
    "invalid_fee": {"fee_xof": -1},
    "missing_occurred_at": {"occurred_at": None},
    "occurred_after_delivery": {"occurred_at": NOON + dt.timedelta(days=1)},
    "missing_recipient": {"transaction_type": "transfer"},
    "missing_merchant": {"transaction_type": "merchant_payment"},
}


def test_each_rule_rejects_its_row_and_nothing_is_lost(frame):
    rows = [_transaction(i, **changes) for i, changes in enumerate(INVALID.values())]
    rows.append(_transaction(99, transaction_id="TX-OK"))
    bronze = frame(tables.BRONZE_TRANSACTIONS, rows)

    rejected = {r["_source_row"]: r for r in silver.rejected_transactions(bronze).collect()}
    assert {row: r["rejection_reasons"] for row, r in rejected.items()} == {
        i: [reason] for i, reason in enumerate(INVALID)
    }
    # Le montant fautif reste consultable tel que reçu.
    assert rejected[list(INVALID).index("invalid_amount")]["amount_xof"] == -500
    assert [r["transaction_id"] for r in silver.valid_transactions(bronze).collect()] == ["TX-OK"]
    assert set(silver._rejection_rules()) == set(INVALID)


def test_null_amount_is_rejected_with_several_reasons(frame):
    bronze = frame(tables.BRONZE_TRANSACTIONS, [_transaction(amount_xof=None, fee_xof=None)])
    [row] = silver.rejected_transactions(bronze).collect()
    assert row["rejection_reasons"] == ["invalid_amount", "invalid_fee"]


def test_duplicates_keep_the_first_arrival(frame):
    next_day = DAY + dt.timedelta(days=1)
    rows = [
        _transaction(5, next_day),
        _transaction(7),
        _transaction(3),
        _transaction(4, transaction_id="TX-2"),
    ]
    result = silver.valid_transactions(frame(tables.BRONZE_TRANSACTIONS, rows)).collect()
    kept = {r["transaction_id"]: (r["ingestion_date"], r["_source_row"]) for r in result}
    assert kept == {"TX-1": (DAY, 3), "TX-2": (DAY, 4)}


def test_missing_agent_is_flagged_but_kept(frame):
    rows = [
        _transaction(0),
        _transaction(1, transaction_id="TX-2", agent_id=None),
        _transaction(
            2,
            transaction_id="TX-3",
            transaction_type="transfer",
            agent_id=None,
            recipient_customer_id="CUS-2",
        ),
    ]
    result = silver.valid_transactions(frame(tables.BRONZE_TRANSACTIONS, rows))
    flags = {r["transaction_id"]: r["is_agent_missing"] for r in result.collect()}
    assert flags == {"TX-1": False, "TX-2": True, "TX-3": False}
    assert result.columns == list(tables.SILVER_TRANSACTIONS.columns)


def test_agents_keep_history_and_customers_keep_latest_state(frame):
    next_day = DAY + dt.timedelta(days=1)
    agents = frame(
        tables.BRONZE_AGENTS,
        [
            _person(tables.BRONZE_AGENTS, i, day, agent_id="AGT-1", tier=tier)
            for i, (day, tier) in enumerate([(DAY, "bronze"), (DAY, "bronze"), (next_day, "gold")])
        ],
    )
    history = silver.agent_history(agents).collect()
    assert {(r["snapshot_date"], r["tier"]) for r in history} == {
        (DAY, "bronze"),
        (next_day, "gold"),
    }
    assert len(history) == 2

    customers = frame(
        tables.BRONZE_CUSTOMERS,
        [
            _person(tables.BRONZE_CUSTOMERS, 0, next_day, customer_id="CUS-1", region="Thiès"),
            _person(tables.BRONZE_CUSTOMERS, 1, DAY, customer_id="CUS-1", region="Dakar"),
        ],
    )
    [latest] = silver.latest_customers(customers).collect()
    assert (latest["snapshot_date"], latest["region"]) == (next_day, "Thiès")
