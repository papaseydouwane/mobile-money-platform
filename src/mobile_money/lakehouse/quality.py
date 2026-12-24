"""Contrôles Soda Core : exécution, historique des résultats et arrêt en cas d'échec."""

import datetime as dt
from pathlib import Path

from pyspark.sql import SparkSession

from mobile_money.lakehouse.merge import merge
from mobile_money.lakehouse.tables import QUALITY_RESULTS

OK = ("pass", "warn")
LAYERS = ("bronze", "silver", "gold")


class QualityError(RuntimeError):
    """Au moins un contrôle a échoué ou n'a pas pu s'exécuter."""


def summarize(results: dict) -> list[tuple[str, str, str, float | None]]:
    """Extrait (table, contrôle, résultat, valeur) du rapport Soda.

    Un contrôle sans résultat n'a pas pu être évalué : il compte comme une erreur, jamais comme
    un succès.
    """
    rows = []
    for check in results["checks"]:
        value = (check.get("diagnostics") or {}).get("value")
        rows.append(
            (
                check["table"],
                check["name"],
                check["outcome"] or "error",
                None if value is None else float(value),
            )
        )
    return rows


def ensure_success(layer: str, rows: list[tuple], has_error_logs: bool) -> None:
    blocking = [f"{name} ({outcome})" for _, name, outcome, _ in rows if outcome not in OK]
    if not rows:
        blocking.append("aucun contrôle exécuté")
    if has_error_logs:
        blocking.append("erreur d'exécution Soda, voir le journal")
    if blocking:
        raise QualityError(f"Contrôles {layer} en échec : " + " ; ".join(blocking))


def check_layer(
    spark: SparkSession,
    catalog: str,
    layer: str,
    start: dt.date,
    end: dt.date,
    checks_folder: Path,
    run_id: str,
) -> dict[str, int]:
    """Contrôle une couche, enregistre chaque résultat, puis échoue si nécessaire."""
    from soda.scan import Scan  # installé seulement sur Databricks

    if layer not in LAYERS:
        raise ValueError(f"couche inconnue : {layer}")
    spark.sql(f"USE CATALOG `{catalog}`")
    spark.sql(f"USE SCHEMA `{layer}`")
    scan = Scan()
    scan.set_scan_definition_name(f"{layer}_{start}_{end}")
    scan.set_data_source_name("spark_df")
    scan.add_spark_session(spark, data_source_name="spark_df")
    scan.add_variables({"CATALOG": catalog, "START": str(start), "END": str(end)})
    scan.add_sodacl_yaml_file(str(checks_folder / f"{layer}.yml"))
    scan.execute()
    print(scan.get_logs_text())

    rows = summarize(scan.get_scan_results())
    if rows:
        _save(spark, catalog, layer, start, end, run_id, rows)
    ensure_success(layer, rows, scan.has_error_logs())
    outcomes = [outcome for _, _, outcome, _ in rows]
    return {outcome: outcomes.count(outcome) for outcome in OK}


def _save(spark, catalog, layer, start, end, run_id, rows) -> None:
    now = dt.datetime.now(dt.UTC)
    data = [(run_id, layer, *row, start, end, now) for row in rows]
    schema = ", ".join(
        f"{name} {type_.split()[0]}" for name, type_ in QUALITY_RESULTS.columns.items()
    )
    merge(
        spark.createDataFrame(data, schema),
        QUALITY_RESULTS.full_name(catalog),
        ["run_id", "layer", "table_name", "check_name"],
    )
