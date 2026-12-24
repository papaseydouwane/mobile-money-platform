"""Teste le DAG dans l'image Airflow. Ignoré sur le PC, où Airflow n'est pas installé."""

import pytest

pytest.importorskip("airflow")

from airflow.dag_processing.dagbag import DagBag
from airflow.sdk.exceptions import ParamValidationError

STEPS = [
    "generate",
    "upload",
    "setup",
    "bronze",
    "check_bronze",
    "silver",
    "check_silver",
    "dbt_build",
    "check_gold",
]


@pytest.fixture(scope="module")
def dag():
    bag = DagBag("/opt/airflow/dags")
    assert bag.import_errors == {}
    return bag.dags["mobile_money_pipeline"]


def test_each_step_waits_for_the_previous_one(dag):
    assert set(dag.task_ids) == set(STEPS)
    for previous, step in zip([None, *STEPS], STEPS, strict=False):
        assert dag.get_task(step).upstream_task_ids == ({previous} if previous else set())
        assert dag.get_task(step).trigger_rule == "all_success"


def test_checks_are_never_retried(dag):
    for step in STEPS:
        retried = step in ("upload", "setup", "bronze", "silver")
        assert dag.get_task(step).retries == (2 if retried else 0), step


def test_nothing_runs_on_its_own_or_in_parallel(dag):
    assert dag.timetable.can_be_scheduled is False
    assert dag.max_active_runs == 1


def test_databricks_steps_run_alone_with_the_requested_period(dag):
    for step in STEPS[2:7] + STEPS[8:]:
        payload = dag.get_task(step).json
        assert payload["only"] == [step]
        assert payload["job_parameters"] == {
            "catalog": "{{ params.catalog }}",
            "start": "{{ params.start }}",
            "end": "{{ params.end }}",
        }


def test_parameters_never_reach_the_shell_command(dag):
    for step in ("generate", "upload", "dbt_build"):
        assert "{{" not in dag.get_task(step).bash_command
        assert dag.get_task(step).append_env is False


@pytest.mark.parametrize(
    ("name", "value"), [("start", "hier"), ("end", "2026-13-01"), ("catalog", "production")]
)
def test_invalid_parameters_are_refused(dag, name, value):
    with pytest.raises(ParamValidationError):
        dag.params.get_param(name).resolve(value=value)
