import dataclasses

import numpy as np
import pytest

from mobile_money.generator import fraud
from mobile_money.generator.config import make_rng
from mobile_money.generator.population import agents_on, customers_on
from mobile_money.generator.rows import take_rows
from mobile_money.generator.transactions import transactions_on


@pytest.fixture(scope="module")
def frauds(config, day):
    return fraud.fraud_columns(
        make_rng(config, "test"), customers_on(config, day), agents_on(config, day), 100
    )


def _rows(columns, scenario):
    return take_rows(columns, np.flatnonzero(columns["fraud_scenario"] == scenario))


@pytest.mark.parametrize("rate", [0, 0.005, 0.05])
def test_injected_rate_is_exact(config, day, rate):
    columns = transactions_on(dataclasses.replace(config, fraud_rate=rate), day)
    assert np.count_nonzero(columns["fraud_scenario"] != "") == round(2_000 * rate)
    assert len(columns["amount"]) == 2_000


def test_burst_hits_distinct_recipients_quickly(frauds):
    bursts = _rows(frauds, fraud.BURST)
    assert len(bursts["amount"]) == 40
    for start in range(0, 40, fraud.BURST_SIZE):
        burst = take_rows(bursts, np.arange(start, start + fraud.BURST_SIZE))
        assert len(set(burst["customer"])) == 1
        assert len(set(burst["recipient"])) == fraud.BURST_SIZE
        assert np.ptp(burst["time_of_day"]) < fraud.BURST_WINDOW


def test_rapid_cash_out_uses_two_agents(frauds):
    rows = _rows(frauds, fraud.RAPID_CASH_OUT)
    assert len(rows["amount"]) == 30
    assert rows["transaction_type"].tolist() == ["deposit", "withdrawal"] * 15
    assert (rows["customer"][::2] == rows["customer"][1::2]).all()
    assert (rows["agent"][::2] != rows["agent"][1::2]).all()
    assert (rows["amount"][1::2] < rows["amount"][::2]).all()
    elapsed = rows["time_of_day"][1::2] - rows["time_of_day"][::2]
    assert ((elapsed > 0) & (elapsed <= fraud.CASH_OUT_WINDOW)).all()


def test_unusual_amounts_are_near_the_ceiling(frauds):
    rows = _rows(frauds, fraud.UNUSUAL_AMOUNT)
    assert len(rows["amount"]) == 30
    assert rows["amount"].min() >= 1_500_000
