"""Commande `setup-airflow` : prépare le compte technique d'Airflow et remplit `.env`.

À relancer pour renouveler le secret avant son expiration. Le secret n'est jamais affiché.
"""

import argparse
import base64
import secrets
from collections.abc import Sequence
from datetime import timedelta
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.service import iam, jobs, sql

from mobile_money.lakehouse.access import assign
from mobile_money.lakehouse.warehouse import warehouse_id

IDENTITY = "mm-airflow"
JOB_NAMES = ("load_lakehouse", "check_gold")
# Un secret oublié finit par ne plus servir.
SECRET_LIFETIME = timedelta(days=90)


def update_env(path: Path, values: dict[str, str]) -> None:
    """Remplace ou ajoute des variables, sans toucher au reste du fichier."""
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    missing = dict(values)
    for index, line in enumerate(lines):
        name = line.split("=", 1)[0].strip()
        if name in values:
            lines[index] = f"{name}={values[name]}"
            missing.pop(name, None)
    lines += [f"{name}={value}" for name, value in missing.items()]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def read_env(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    pairs = (line.split("=", 1) for line in path.read_text(encoding="utf-8").splitlines())
    return {pair[0].strip(): pair[1].strip() for pair in pairs if len(pair) == 2}


def local_secrets(current: dict[str, str]) -> dict[str, str]:
    """Secrets internes à Airflow, tirés une seule fois : les changer invaliderait sa base."""
    generated = {
        "AIRFLOW_ADMIN_PASSWORD": secrets.token_urlsafe(16),
        "AIRFLOW_DB_PASSWORD": secrets.token_hex(16),
        "AIRFLOW_JWT_SECRET": secrets.token_hex(32),
        "AIRFLOW_FERNET_KEY": base64.urlsafe_b64encode(secrets.token_bytes(32)).decode(),
    }
    return {name: value for name, value in generated.items() if not current.get(name)}


def find_job(client: WorkspaceClient, name: str) -> int:
    """Retrouve un job du bundle, que le mode développement préfixe par `[dev …]`."""
    found = [
        job.job_id
        for job in client.jobs.list()
        if job.settings.name == name or job.settings.name.endswith(f"] {name}")
    ]
    if len(found) != 1:
        raise RuntimeError(
            f"{len(found)} job(s) {name} : lancer d'abord `databricks bundle deploy`"
        )
    return found[0]


def setup(client: WorkspaceClient, catalogs: Sequence[str], env_file: Path) -> None:
    identity = next(
        iter(client.service_principals.list(filter=f'displayName eq "{IDENTITY}"')), None
    )
    if identity is None:
        identity = client.service_principals.create(
            display_name=IDENTITY,
            entitlements=[
                iam.ComplexValue(value="workspace-access"),
                iam.ComplexValue(value="databricks-sql-access"),
            ],
        )
    principal = identity.application_id

    for catalog in catalogs:
        assign(client, catalog, principal, "orchestrator")
        print(f"droits du rôle orchestrator donnés dans {catalog}")
    warehouse = warehouse_id(client)
    client.warehouses.update_permissions(
        warehouse,
        access_control_list=[
            sql.WarehouseAccessControlRequest(
                service_principal_name=principal,
                permission_level=sql.WarehousePermissionLevel.CAN_USE,
            )
        ],
    )
    job_ids = {name: find_job(client, name) for name in JOB_NAMES}
    for job_id in job_ids.values():
        client.jobs.update_permissions(
            str(job_id),
            access_control_list=[
                jobs.JobAccessControlRequest(
                    service_principal_name=principal,
                    permission_level=jobs.JobPermissionLevel.CAN_MANAGE_RUN,
                )
            ],
        )

    proxy = client.service_principal_secrets_proxy
    previous = [secret.id for secret in proxy.list(identity.id)]
    secret = proxy.create(identity.id, lifetime=f"{int(SECRET_LIFETIME.total_seconds())}s")
    update_env(
        env_file,
        {
            "MM_AIRFLOW_CLIENT_ID": principal,
            "MM_AIRFLOW_CLIENT_SECRET": secret.secret,
            **{f"MM_{name.upper()}_JOB_ID": str(job_id) for name, job_id in job_ids.items()},
            **local_secrets(read_env(env_file)),
        },
    )
    # Après l'écriture : en cas d'erreur, l'ancien secret marche encore.
    for secret_id in previous:
        proxy.delete(identity.id, secret_id)
    print(f"{IDENTITY} prêt, secret valable {SECRET_LIFETIME.days} jours écrit dans {env_file}")


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="setup-airflow", description=__doc__)
    parser.add_argument("--profile", help="profil de connexion Databricks")
    parser.add_argument("--catalog", nargs="+", default=["workspace"], dest="catalogs")
    parser.add_argument("--env-file", type=Path, default=Path(".env"))
    args = parser.parse_args(argv)
    setup(WorkspaceClient(profile=args.profile), args.catalogs, args.env_file)


if __name__ == "__main__":
    main()
