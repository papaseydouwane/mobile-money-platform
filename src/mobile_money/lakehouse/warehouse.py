"""Exécution d'une requête SQL depuis la machine locale."""

import time

from databricks.sdk import WorkspaceClient


def warehouse_id(client: WorkspaceClient) -> str:
    """Free Edition n'autorise qu'un SQL warehouse : on prend celui qui existe."""
    warehouse = next(iter(client.warehouses.list()), None)
    if warehouse is None:
        raise RuntimeError("aucun SQL warehouse dans ce workspace")
    return warehouse.id


def query(client: WorkspaceClient, warehouse: str, statement: str) -> list[list[str | None]]:
    response = client.statement_execution.execute_statement(
        statement=statement, warehouse_id=warehouse, wait_timeout="50s"
    )
    while response.status.state.value in ("PENDING", "RUNNING"):
        time.sleep(1)
        response = client.statement_execution.get_statement(response.statement_id)
    if response.status.state.value != "SUCCEEDED":
        error = response.status.error
        raise RuntimeError(error.message if error else response.status.state.value)
    return (response.result.data_array if response.result else None) or []
