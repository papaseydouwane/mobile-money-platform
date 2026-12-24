import dataclasses
import datetime as dt

import pytest

from mobile_money.generator.config import GeneratorConfig
from mobile_money.generator.identities import REGIONS
from mobile_money.generator.population import agents_table, customers_table


@pytest.mark.parametrize(
    ("build", "key", "size"),
    [(customers_table, "customer_id", 500), (agents_table, "agent_id", 50)],
)
def test_keys_are_unique_and_regions_known(config, day, build, key, size):
    table = build(config, day)
    table.validate(full=True)
    assert table.num_rows == size
    assert len(set(table[key].to_pylist())) == size
    assert set(table["region"].to_pylist()) <= set(REGIONS)
    assert set(table["snapshot_date"].to_pylist()) == {day}


def test_phone_numbers_are_unique_and_impossible(config, day):
    phones = (
        customers_table(config, day)["phone_number"].to_pylist()
        + agents_table(config, day)["phone_number"].to_pylist()
    )
    assert len(set(phones)) == len(phones)
    assert all(p.startswith("+22100") and len(p) == 13 for p in phones)


def test_agents_change_over_time_but_keep_their_identity(config):
    start = config.simulation_start
    first = agents_table(config, start)
    later = agents_table(config, start + dt.timedelta(days=120))
    for stable in ("agent_id", "first_name", "last_name", "phone_number", "opened_date"):
        assert first[stable].equals(later[stable])
    for changing in ("region", "tier", "status"):
        assert not first[changing].equals(later[changing])


def test_no_change_when_rate_is_zero(config):
    frozen = dataclasses.replace(config, agent_change_rate=0)
    start = config.simulation_start
    first = agents_table(frozen, start).drop_columns("snapshot_date")
    later = agents_table(frozen, start + dt.timedelta(days=30)).drop_columns("snapshot_date")
    assert first.equals(later)


def test_day_before_simulation_is_rejected(config):
    with pytest.raises(ValueError, match="précède"):
        agents_table(config, config.simulation_start - dt.timedelta(days=1))


def test_default_population_is_the_same_on_every_system():
    """Valeurs déjà chargées en bronze : les changer rendrait l'historique incohérent."""
    config = GeneratorConfig()
    first = customers_table(config, config.simulation_start).slice(0, 2).to_pylist()
    assert [(p["first_name"], p["last_name"], p["birth_date"]) for p in first] == [
        ("Boubacar", "Dia", dt.date(1986, 1, 17)),
        ("Babacar", "Sy", dt.date(1993, 9, 19)),
    ]
