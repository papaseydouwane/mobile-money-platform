"""Ligne de commande `generate-data`."""

import argparse
import datetime as dt
from collections.abc import Sequence
from pathlib import Path

from mobile_money.generator.config import GeneratorConfig
from mobile_money.generator.export import write_day

DEFAULT_DAYS = 30


def _parse_args(argv: Sequence[str] | None) -> tuple[GeneratorConfig, list[dt.date], Path]:
    defaults = GeneratorConfig()
    parser = argparse.ArgumentParser(
        prog="generate-data",
        description="Génère des données de mobile money fictives au format Parquet.",
    )
    day = dt.date.fromisoformat
    parser.add_argument("--start", type=day, help="premier jour (défaut : début de simulation)")
    parser.add_argument(
        "--end", type=day, help=f"dernier jour inclus (défaut : --start, ou {DEFAULT_DAYS} jours)"
    )
    parser.add_argument("--output", type=Path, default=Path("data"), help="dossier de sortie")
    parser.add_argument("--simulation-start", type=day, default=defaults.simulation_start)
    parser.add_argument("--seed", type=int, default=defaults.seed)
    parser.add_argument("--customers", type=int, default=defaults.customer_count)
    parser.add_argument("--agents", type=int, default=defaults.agent_count)
    parser.add_argument("--transactions-per-day", type=int, default=defaults.transactions_per_day)
    parser.add_argument("--fraud-rate", type=float, default=defaults.fraud_rate)
    parser.add_argument("--duplicate-rate", type=float, default=defaults.duplicate_rate)
    parser.add_argument("--late-rate", type=float, default=defaults.late_rate)
    parser.add_argument("--missing-agent-rate", type=float, default=defaults.missing_agent_rate)
    args = parser.parse_args(argv)

    try:
        config = GeneratorConfig(
            seed=args.seed,
            simulation_start=args.simulation_start,
            customer_count=args.customers,
            agent_count=args.agents,
            transactions_per_day=args.transactions_per_day,
            fraud_rate=args.fraud_rate,
            duplicate_rate=args.duplicate_rate,
            late_rate=args.late_rate,
            missing_agent_rate=args.missing_agent_rate,
        )
    except ValueError as error:
        parser.error(str(error))

    start = args.start or config.simulation_start
    if args.end:
        end = args.end
    elif args.start:
        end = start
    else:
        end = start + dt.timedelta(days=DEFAULT_DAYS - 1)
    if start < config.simulation_start:
        parser.error(f"--start précède le début de la simulation ({config.simulation_start})")
    if end < start:
        parser.error("--end précède --start")
    days = [start + dt.timedelta(days=n) for n in range((end - start).days + 1)]
    return config, days, args.output


def main(argv: Sequence[str] | None = None) -> None:
    config, days, output = _parse_args(argv)
    for day in days:
        counts = write_day(config, day, output)
        print(day, " ".join(f"{name}={count}" for name, count in counts.items()), flush=True)


if __name__ == "__main__":
    main()
