import datetime as dt

import pytest

from mobile_money.generator.config import GeneratorConfig


@pytest.fixture(scope="session")
def config() -> GeneratorConfig:
    """Simulation réduite, pour des tests rapides."""
    return GeneratorConfig(customer_count=500, agent_count=50, transactions_per_day=2_000)


@pytest.fixture(scope="session")
def day(config) -> dt.date:
    """Cinquième jour : les retardataires des jours précédents sont déjà présents."""
    return config.simulation_start + dt.timedelta(days=4)
