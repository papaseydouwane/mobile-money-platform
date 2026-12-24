"""Paramètres de la simulation et aléatoire reproductible."""

import datetime as dt
import zlib
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class GeneratorConfig:
    """Paramètres d'une simulation. Figé, donc utilisable comme clé de cache."""

    seed: int = 42
    # Premier jour simulé : l'état des agents et clients évolue à partir de cette date.
    simulation_start: dt.date = dt.date(2026, 11, 1)

    customer_count: int = 10_000
    agent_count: int = 500
    merchant_count: int = 300
    transactions_per_day: int = 20_000

    # Part de la population modifiée chaque jour.
    agent_change_rate: float = 0.003
    customer_change_rate: float = 0.0005

    failed_rate: float = 0.02
    fraud_rate: float = 0.005

    # Défauts volontaires.
    duplicate_rate: float = 0.005
    late_rate: float = 0.01
    missing_agent_rate: float = 0.005
    max_late_days: int = 3

    def __post_init__(self) -> None:
        if self.seed < 0:
            raise ValueError("seed doit être positif ou nul")
        # Une rafale de fraude vise 8 destinataires distincts : il faut de la marge.
        if self.customer_count < 100 or self.agent_count < 10 or self.merchant_count < 1:
            raise ValueError("minimum : 100 clients, 10 agents, 1 marchand")
        if self.transactions_per_day < 1:
            raise ValueError("transactions_per_day doit être supérieur à 0")
        if self.max_late_days < 1:
            raise ValueError("max_late_days doit être supérieur à 0")
        for name in (
            "agent_change_rate",
            "customer_change_rate",
            "failed_rate",
            "fraud_rate",
            "duplicate_rate",
            "late_rate",
            "missing_agent_rate",
        ):
            if not 0 <= getattr(self, name) <= 1:
                raise ValueError(f"{name} doit être compris entre 0 et 1")


def make_rng(
    config: GeneratorConfig, stream: str, day: dt.date | None = None
) -> np.random.Generator:
    """Crée un générateur propre à un usage (`stream`) et à un jour.

    Chaque jour a son propre aléatoire : générer le 5 seul ou dans une période du 1er au 30
    donne donc le même résultat. crc32 est stable, contrairement à hash() qui varie à chaque
    lancement de Python.
    """
    return np.random.default_rng(
        [config.seed, zlib.crc32(stream.encode()), day.toordinal() if day else 0]
    )
