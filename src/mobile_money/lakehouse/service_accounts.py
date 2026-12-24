"""Comptes techniques : création, accès au SQL warehouse et renouvellement du secret."""

from collections.abc import Callable
from datetime import timedelta

from databricks.sdk import WorkspaceClient
from databricks.sdk.service import iam, sql

from mobile_money.lakehouse.warehouse import warehouse_id

# Un secret oublié finit par ne plus servir.
SECRET_LIFETIME = timedelta(days=90)


def find_or_create(client: WorkspaceClient, name: str) -> iam.ServicePrincipal:
    """Renvoie le compte, avec le droit d'utiliser le SQL warehouse."""
    account = next(iter(client.service_principals.list(filter=f'displayName eq "{name}"')), None)
    if account is None:
        account = client.service_principals.create(
            display_name=name,
            entitlements=[
                iam.ComplexValue(value="workspace-access"),
                iam.ComplexValue(value="databricks-sql-access"),
            ],
        )
    client.warehouses.update_permissions(
        warehouse_id(client),
        access_control_list=[
            sql.WarehouseAccessControlRequest(
                service_principal_name=account.application_id,
                permission_level=sql.WarehousePermissionLevel.CAN_USE,
            )
        ],
    )
    return account


def renew_secret(
    client: WorkspaceClient, account: iam.ServicePrincipal, store: Callable[[str], None]
) -> None:
    """Crée un secret, le confie à `store`, puis supprime les anciens.

    Dans cet ordre : si l'enregistrement échoue, l'ancien secret marche encore.
    """
    proxy = client.service_principal_secrets_proxy
    previous = [secret.id for secret in proxy.list(account.id)]
    secret = proxy.create(account.id, lifetime=f"{int(SECRET_LIFETIME.total_seconds())}s")
    try:
        store(secret.secret)
    except Exception:
        proxy.delete(account.id, secret.id)
        raise
    for secret_id in previous:
        proxy.delete(account.id, secret_id)
