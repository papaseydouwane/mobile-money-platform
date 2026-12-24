import numpy as np
import pytest

from mobile_money.generator.population import agents_on, customers_on
from mobile_money.generator.rows import MICROSECONDS_PER_DAY, NO_REFERENCE, compute_fees
from mobile_money.generator.transactions import MAX_AMOUNT, MIN_AMOUNT, transactions_on


@pytest.fixture(scope="module")
def columns(config, day):
    return transactions_on(config, day)


def test_volume_and_unique_ids(config, columns):
    assert len(columns["amount"]) == config.transactions_per_day
    assert len(set(columns["transaction_id"])) == config.transactions_per_day


def test_amounts_are_bounded_integers(columns):
    assert columns["amount"].dtype == np.int64
    assert columns["fee"].dtype == np.int64
    assert columns["amount"].min() >= MIN_AMOUNT
    assert columns["amount"].max() <= MAX_AMOUNT


def test_fees_round_up_and_are_capped():
    types = np.array(["withdrawal", "transfer", "transfer", "deposit"], dtype=object)
    assert compute_fees(types, np.array([100, 101, 2_000_000, 5_000])).tolist() == [1, 2, 5_000, 0]


def test_references_match_transaction_type(columns):
    types = columns["transaction_type"]
    is_cash = np.isin(types, ["deposit", "withdrawal"])
    assert np.array_equal(columns["agent"] != NO_REFERENCE, is_cash)
    assert np.array_equal(columns["recipient"] != NO_REFERENCE, types == "transfer")
    assert np.array_equal(columns["merchant"] != NO_REFERENCE, types == "merchant_payment")


def test_only_active_people_take_part(config, day, columns):
    active_customers = customers_on(config, day).active_indexes
    active_agents = agents_on(config, day).active_indexes
    recipients = columns["recipient"][columns["recipient"] != NO_REFERENCE]
    agents = columns["agent"][columns["agent"] != NO_REFERENCE]
    assert np.isin(columns["customer"], active_customers).all()
    assert np.isin(recipients, active_customers).all()
    assert np.isin(agents, active_agents).all()


def test_nobody_transfers_to_themselves(columns):
    assert (columns["customer"] != columns["recipient"]).all()


def test_transactions_stay_within_the_day(day, columns):
    midnight = np.datetime64(day, "us").astype(np.int64)
    assert columns["occurred_at"].min() >= midnight
    assert columns["occurred_at"].max() < midnight + MICROSECONDS_PER_DAY
