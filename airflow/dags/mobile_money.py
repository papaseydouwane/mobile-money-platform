"""Rejoue toute la chaîne mobile money pour une période, de la génération aux contrôles de gold.

Airflow ne traite aucune donnée : il lance les étapes, les surveille et les relance.
"""

import datetime as dt

from airflow.providers.databricks.operators.databricks import DatabricksRunNowOperator
from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param, chain

PROJECT = "/opt/mobile-money"
PYTHON = "/home/airflow/project-venv/bin/python"
DBT = "/home/airflow/project-venv/bin/dbt"

# Une panne passagère mérite un nouvel essai. Un contrôle qui échoue redonnerait le même verdict.
RETRY = {
    "retries": 2,
    "retry_delay": dt.timedelta(seconds=30),
    "retry_exponential_backoff": 2,
    "max_retry_delay": dt.timedelta(minutes=5),
}
NO_RETRY = {"retries": 0}

# Les paramètres passent par l'environnement, jamais dans la commande : pas d'injection possible.
PERIOD = {"START": "{{ params.start }}", "END": "{{ params.end }}"}
CATALOG = "{{ params.catalog }}"
CONNECTION = "conn.databricks_default"


def project_command(task_id: str, command: str, env: dict[str, str], **options) -> BashOperator:
    """Commande du projet, dans son propre environnement Python."""
    return BashOperator(
        task_id=task_id,
        bash_command=command,
        cwd=PROJECT,
        env={"PATH": "/usr/bin:/bin", "HOME": "/tmp", "PYTHONPATH": f"{PROJECT}/src", **env},
        append_env=False,
        **options,
    )


def databricks_step(job: str, step: str, **options) -> DatabricksRunNowOperator:
    """Lance une seule étape d'un job Databricks et attend sa fin."""
    return DatabricksRunNowOperator(
        task_id=step,
        json={
            "job_id": f"{{{{ var.value.{job}_job_id }}}}",
            "only": [step],
            "job_parameters": {
                "catalog": CATALOG,
                "start": PERIOD["START"],
                "end": PERIOD["END"],
            },
        },
        polling_period_seconds=10,
        **options,
    )


with DAG(
    dag_id="mobile_money_pipeline",
    description="Génération, bronze, silver, gold et contrôles pour une période",
    doc_md=__doc__,
    # Lancement manuel : le PC peut être éteint et le quota gratuit est limité.
    schedule=None,
    # Deux exécutions simultanées écriraient les mêmes fichiers et les mêmes tables.
    max_active_runs=1,
    params={
        "start": Param("2026-11-01", type="string", format="date", title="Premier jour"),
        "end": Param("2026-11-30", type="string", format="date", title="Dernier jour inclus"),
        "catalog": Param("workspace", enum=["workspace", "mobile_money_test"], title="Catalogue"),
    },
    default_args={"execution_timeout": dt.timedelta(minutes=30)},
    tags=["mobile-money"],
):
    generate = project_command(
        "generate",
        f'{PYTHON} -m mobile_money.generator.cli --start "$START" --end "$END"',
        PERIOD,
        # Calcul local et reproductible : un nouvel essai échouerait de la même façon.
        **NO_RETRY,
    )
    upload = project_command(
        "upload",
        f"{PYTHON} -m mobile_money.lakehouse.upload"
        ' --start "$START" --end "$END" --catalog "$CATALOG"',
        {
            **PERIOD,
            "CATALOG": CATALOG,
            "DATABRICKS_HOST": f"https://{{{{ {CONNECTION}.host }}}}",
            "DATABRICKS_CLIENT_ID": f"{{{{ {CONNECTION}.login }}}}",
            "DATABRICKS_CLIENT_SECRET": f"{{{{ {CONNECTION}.password }}}}",
        },
        **RETRY,
    )
    setup = databricks_step("load_lakehouse", "setup", **RETRY)
    bronze = databricks_step("load_lakehouse", "bronze", **RETRY)
    check_bronze = databricks_step("load_lakehouse", "check_bronze", **NO_RETRY)
    silver = databricks_step("load_lakehouse", "silver", **RETRY)
    check_silver = databricks_step("load_lakehouse", "check_silver", **NO_RETRY)
    dbt_build = project_command(
        "dbt_build",
        f"{DBT} build --target service",
        {
            "DBT_PROJECT_DIR": f"{PROJECT}/dbt",
            "DBT_PROFILES_DIR": f"{PROJECT}/dbt",
            # Le projet est monté en lecture seule.
            "DBT_TARGET_PATH": "/tmp/dbt/target",
            "DBT_LOG_PATH": "/tmp/dbt/logs",
            "DBT_DATABRICKS_HOST": f"{{{{ {CONNECTION}.host }}}}",
            "DBT_DATABRICKS_HTTP_PATH": "{{ var.value.warehouse_http_path }}",
            "DBT_DATABRICKS_CATALOG": CATALOG,
            "DBT_DATABRICKS_CLIENT_ID": f"{{{{ {CONNECTION}.login }}}}",
            "DBT_DATABRICKS_CLIENT_SECRET": f"{{{{ {CONNECTION}.password }}}}",
        },
        # dbt mêle construction et tests : il retente lui-même les coupures (connect_retries).
        **NO_RETRY,
    )
    check_gold = databricks_step("check_gold", "check_gold", **NO_RETRY)

    chain(
        generate, upload, setup, bronze, check_bronze, silver, check_silver, dbt_build, check_gold
    )
