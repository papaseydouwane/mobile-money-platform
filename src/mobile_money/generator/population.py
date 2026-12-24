"""Clients et agents : population de départ, puis évolutions quotidiennes."""

import datetime as dt
from dataclasses import dataclass, replace
from functools import lru_cache

import numpy as np
import pyarrow as pa
from faker import Faker

from mobile_money.generator import schemas
from mobile_money.generator.config import GeneratorConfig, make_rng
from mobile_money.generator.identities import (
    REGION_WEIGHTS,
    REGIONS,
    fictitious_phone,
    make_faker,
)

KYC_LEVELS = ("basic", "standard", "full")
AGENT_TIERS = ("bronze", "silver", "gold")
ACTIVE = "active"
SUSPENDED = "suspended"

EPOCH = dt.date(1970, 1, 1)
SECONDS_PER_DAY = 86_400
# Naissances de 1950 à 2007, en secondes depuis 1970.
BIRTH_SECONDS = tuple(
    (day - EPOCH).days * SECONDS_PER_DAY for day in (dt.date(1950, 1, 1), dt.date(2007, 12, 31))
)


@dataclass(frozen=True)
class People:
    """État des clients ou des agents un jour donné. La position dans les tableaux est l'identité.

    `level` désigne le niveau KYC d'un client ou le niveau commercial d'un agent.
    """

    first_name: np.ndarray
    last_name: np.ndarray
    phone_number: np.ndarray
    joined_date: np.ndarray
    region: np.ndarray
    level: np.ndarray
    status: np.ndarray
    birth_date: np.ndarray | None = None

    def __len__(self) -> int:
        return len(self.region)

    @property
    def active_indexes(self) -> np.ndarray:
        return np.flatnonzero(self.status == ACTIVE)


def customer_id(index: int) -> str:
    return f"CUS-{index:07d}"


def agent_id(index: int) -> str:
    return f"AGT-{index:05d}"


def merchant_id(index: int) -> str:
    return f"MER-{index:05d}"


def _birth_date(faker: Faker) -> dt.date:
    """Date de naissance identique sous Windows et Linux.

    Les dates de Faker ne conviennent pas : date_of_birth() dépend du jour de l'exécution, et
    date_between_dates() tire autrement selon le système. Le tirage se fait en secondes pour
    redonner les fichiers déjà livrés.
    """
    second = faker.random.randint(*BIRTH_SECONDS)
    return EPOCH + dt.timedelta(days=second // SECONDS_PER_DAY)


def _initial_people(
    config: GeneratorConfig,
    stream: str,
    count: int,
    role_digit: int,
    levels: tuple[str, ...],
    level_weights: tuple[float, ...],
    with_birth_date: bool,
) -> People:
    rng = make_rng(config, stream)
    faker = make_faker(int(rng.integers(2**32)))
    start = config.simulation_start

    def objects(values) -> np.ndarray:
        return np.array(list(values), dtype=object)

    birth_dates = objects(_birth_date(faker) for _ in range(count)) if with_birth_date else None
    numbers = rng.choice(1_000_000, size=count, replace=False)
    return People(
        first_name=objects(faker.west_african_first_name() for _ in range(count)),
        last_name=objects(faker.west_african_last_name() for _ in range(count)),
        phone_number=objects(fictitious_phone(role_digit, int(n)) for n in numbers),
        joined_date=objects(
            start - dt.timedelta(days=int(d)) for d in rng.integers(1, 1_000, size=count)
        ),
        region=rng.choice(
            np.array(REGIONS, dtype=object), size=count, p=list(REGION_WEIGHTS.values())
        ),
        level=rng.choice(np.array(levels, dtype=object), size=count, p=level_weights),
        status=np.full(count, ACTIVE, dtype=object),
        birth_date=birth_dates,
    )


def _evolve(
    people: People, rng: np.random.Generator, change_rate: float, levels: tuple[str, ...]
) -> People:
    """Applique les changements d'un jour : région, niveau ou statut."""
    changed = np.flatnonzero(rng.random(len(people)) < change_rate)
    region, level, status = people.region.copy(), people.level.copy(), people.status.copy()

    def another(options: tuple[str, ...], current: str) -> str:
        return str(rng.choice([option for option in options if option != current]))

    for index in changed:
        attribute = rng.choice(["region", "level", "status"], p=[0.4, 0.4, 0.2])
        if attribute == "region":
            region[index] = another(REGIONS, region[index])
        elif attribute == "level":
            level[index] = another(levels, level[index])
        else:
            status[index] = another((ACTIVE, SUSPENDED), status[index])
    return replace(people, region=region, level=level, status=status)


@lru_cache(maxsize=4)
def _initial_customers(config: GeneratorConfig) -> People:
    return _initial_people(
        config, "customers", config.customer_count, 1, KYC_LEVELS, (0.5, 0.35, 0.15), True
    )


@lru_cache(maxsize=4)
def _initial_agents(config: GeneratorConfig) -> People:
    return _initial_people(
        config, "agents", config.agent_count, 2, AGENT_TIERS, (0.6, 0.3, 0.1), False
    )


@lru_cache(maxsize=8)
def customers_on(config: GeneratorConfig, day: dt.date) -> People:
    people = _initial_customers(config)
    for current in _days_of_change(config, day):
        rng = make_rng(config, "customer_changes", current)
        people = _evolve(people, rng, config.customer_change_rate, KYC_LEVELS)
    return people


@lru_cache(maxsize=8)
def agents_on(config: GeneratorConfig, day: dt.date) -> People:
    people = _initial_agents(config)
    for current in _days_of_change(config, day):
        rng = make_rng(config, "agent_changes", current)
        people = _evolve(people, rng, config.agent_change_rate, AGENT_TIERS)
    return people


def _days_of_change(config: GeneratorConfig, day: dt.date) -> list[dt.date]:
    """Jours à rejouer depuis l'état initial, qui est celui du premier jour simulé."""
    elapsed = (day - config.simulation_start).days
    if elapsed < 0:
        raise ValueError(f"{day} précède le début de la simulation ({config.simulation_start})")
    return [config.simulation_start + dt.timedelta(days=n) for n in range(1, elapsed + 1)]


def customers_table(config: GeneratorConfig, day: dt.date) -> pa.Table:
    people = customers_on(config, day)
    return pa.table(
        {
            "snapshot_date": [day] * len(people),
            "customer_id": [customer_id(i) for i in range(len(people))],
            "first_name": people.first_name,
            "last_name": people.last_name,
            "phone_number": people.phone_number,
            "birth_date": people.birth_date,
            "region": people.region,
            "kyc_level": people.level,
            "status": people.status,
            "signup_date": people.joined_date,
        },
        schema=schemas.CUSTOMERS,
    )


def agents_table(config: GeneratorConfig, day: dt.date) -> pa.Table:
    people = agents_on(config, day)
    return pa.table(
        {
            "snapshot_date": [day] * len(people),
            "agent_id": [agent_id(i) for i in range(len(people))],
            "first_name": people.first_name,
            "last_name": people.last_name,
            "phone_number": people.phone_number,
            "region": people.region,
            "tier": people.level,
            "status": people.status,
            "opened_date": people.joined_date,
        },
        schema=schemas.AGENTS,
    )
