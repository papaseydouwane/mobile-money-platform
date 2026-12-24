import pytest

from mobile_money.generator import schemas
from mobile_money.generator.config import GeneratorConfig, make_rng


@pytest.mark.parametrize(
    "invalid",
    [
        {"seed": -1},
        {"fraud_rate": 1.5},
        {"late_rate": -0.1},
        {"customer_count": 5},
        {"transactions_per_day": 0},
        {"max_late_days": 0},
    ],
)
def test_invalid_config_is_rejected(invalid):
    with pytest.raises(ValueError):  # noqa: PT011
        GeneratorConfig(**invalid)


def test_random_streams_are_independent_and_replayable():
    config = GeneratorConfig()
    draw = make_rng(config, "a").integers(1_000_000, size=5).tolist()
    assert make_rng(config, "a").integers(1_000_000, size=5).tolist() == draw
    assert make_rng(config, "b").integers(1_000_000, size=5).tolist() != draw


def test_amounts_are_integers_and_timestamps_are_utc():
    assert str(schemas.TRANSACTIONS.field("amount_xof").type) == "int64"
    assert str(schemas.TRANSACTIONS.field("fee_xof").type) == "int64"
    assert schemas.TRANSACTIONS.field("occurred_at").type.tz == "UTC"


def test_fraud_never_appears_in_delivered_transactions():
    assert not [name for name in schemas.TRANSACTIONS.names if "fraud" in name]
