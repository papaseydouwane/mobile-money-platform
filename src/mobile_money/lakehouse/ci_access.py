"""Commande `setup-ci` : prépare le compte technique de la CI et ses secrets GitHub.

À relancer pour renouveler le secret avant son expiration. Rien de secret n'est affiché.
"""

import argparse
import subprocess
from collections.abc import Sequence

from databricks.sdk import WorkspaceClient

from mobile_money.lakehouse.service_accounts import SECRET_LIFETIME, find_or_create, renew_secret
from mobile_money.lakehouse.warehouse import query, warehouse_id

IDENTITY = "mm-ci"
CI_CATALOG = "mobile_money_ci"


def access_statements(source_catalog: str, principal: str) -> list[str]:
    """La CI lit silver, masqué, et n'écrit que dans son propre catalogue."""
    return [
        f"CREATE CATALOG IF NOT EXISTS `{CI_CATALOG}` "
        "COMMENT 'Construction de gold par la CI. Aucun rapport ne doit la lire.'",
        f"GRANT USE CATALOG, CREATE SCHEMA ON CATALOG `{CI_CATALOG}` TO `{principal}`",
        f"GRANT USE CATALOG ON CATALOG `{source_catalog}` TO `{principal}`",
        f"GRANT USE SCHEMA, SELECT ON SCHEMA `{source_catalog}`.`silver` TO `{principal}`",
    ]


def set_github_secret(repository: str, name: str, value: str) -> None:
    # Par l'entrée standard : un argument serait visible dans la liste des processus.
    subprocess.run(
        ["gh", "secret", "set", name, "--repo", repository],
        input=value,
        text=True,
        check=True,
        capture_output=True,
    )


def setup(client: WorkspaceClient, source_catalog: str, repository: str) -> None:
    account = find_or_create(client, IDENTITY)
    warehouse = warehouse_id(client)
    for statement in access_statements(source_catalog, account.application_id):
        query(client, warehouse, statement)

    settings = {
        "DBT_DATABRICKS_HOST": client.config.host.removeprefix("https://"),
        "DBT_DATABRICKS_HTTP_PATH": f"/sql/1.0/warehouses/{warehouse}",
        "DBT_DATABRICKS_CLIENT_ID": account.application_id,
    }
    for name, value in settings.items():
        set_github_secret(repository, name, value)
    renew_secret(
        client,
        account,
        lambda secret: set_github_secret(repository, "DBT_DATABRICKS_CLIENT_SECRET", secret),
    )
    print(f"{IDENTITY} prêt, secret valable {SECRET_LIFETIME.days} jours confié à {repository}")


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="setup-ci", description=__doc__)
    parser.add_argument("repository", help="dépôt GitHub, sous la forme compte/nom")
    parser.add_argument("--profile", help="profil de connexion Databricks")
    parser.add_argument("--catalog", default="workspace", help="catalogue où lire silver")
    args = parser.parse_args(argv)
    setup(WorkspaceClient(profile=args.profile), args.catalog, args.repository)


if __name__ == "__main__":
    main()
