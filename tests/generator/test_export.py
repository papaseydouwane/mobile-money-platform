import datetime as dt

import pyarrow.parquet as pq
import pytest

from mobile_money.generator import landing, population, schemas, transactions
from mobile_money.generator.cli import _parse_args, main

SMALL = ["--customers", "200", "--agents", "20", "--transactions-per-day", "500"]


def _generate(output, *args):
    # Sans cache, chaque appel se comporte comme un nouveau lancement du programme.
    for function in (
        population._initial_customers,
        population._initial_agents,
        population.customers_on,
        population.agents_on,
        transactions.transactions_on,
        landing._deliveries,
    ):
        function.cache_clear()
    main([*SMALL, "--output", str(output), *args])
    return {
        path.relative_to(output).as_posix(): path.read_bytes()
        for path in output.rglob("*")
        if path.is_file()
    }


def test_same_seed_gives_identical_files(tmp_path):
    period = ("--start", "2026-11-01", "--end", "2026-11-03")
    first = _generate(tmp_path / "a", *period)
    assert first == _generate(tmp_path / "b", *period)
    assert first == _generate(tmp_path / "a", *period)  # rejouer sur place ne change rien
    assert len(first) == 3 * 4


def test_another_seed_gives_other_data(tmp_path):
    first = _generate(tmp_path / "a", "--start", "2026-11-01")
    second = _generate(tmp_path / "b", "--start", "2026-11-01", "--seed", "7")
    assert all(first[name] != second[name] for name in first)


def test_day_does_not_depend_on_the_requested_period(tmp_path):
    period = _generate(tmp_path / "period", "--start", "2026-11-01", "--end", "2026-11-05")
    alone = _generate(tmp_path / "alone", "--start", "2026-11-05")
    assert len(alone) == 4
    assert all(period[name] == content for name, content in alone.items())


def test_files_follow_layout_and_schema(tmp_path):
    _generate(tmp_path, "--start", "2026-11-02")
    expected = {
        "landing/customers/ingestion_date=2026-11-02": schemas.CUSTOMERS,
        "landing/agents/ingestion_date=2026-11-02": schemas.AGENTS,
        "landing/transactions/ingestion_date=2026-11-02": schemas.TRANSACTIONS,
        "evaluation/fraud_labels/occurred_date=2026-11-02": schemas.FRAUD_LABELS,
    }
    for folder, schema in expected.items():
        assert pq.read_schema(tmp_path / folder / "part-0000.parquet").equals(schema)


def test_default_period_is_thirty_days():
    _, days, _ = _parse_args([])
    assert len(days) == 30
    assert days[0] == dt.date(2026, 11, 1)


@pytest.mark.parametrize(
    "arguments",
    [
        ["--start", "2020-01-01"],
        ["--start", "2026-11-05", "--end", "2026-11-04"],
        ["--start", "pas-une-date"],
        ["--fraud-rate", "2"],
    ],
)
def test_invalid_arguments_stop_with_an_error(tmp_path, arguments):
    with pytest.raises(SystemExit) as error:
        main([*arguments, "--output", str(tmp_path)])
    assert error.value.code == 2
    assert not list(tmp_path.iterdir())
