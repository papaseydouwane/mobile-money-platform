"""Commande `manage-access` : attribue un rôle à un compte, ou prouve que les rôles agissent.

Les droits sont donnés directement aux comptes, car Unity Catalog refuse les groupes locaux, les
seuls disponibles en Free Edition. Dans une entreprise, ces rôles seraient des groupes de compte.
"""

import argparse
import re
from collections.abc import Sequence
from datetime import timedelta

from databricks.sdk import WorkspaceClient

from mobile_money.lakehouse.governance import GOVERNANCE_SCHEMA
from mobile_money.lakehouse.tables import quote
from mobile_money.lakehouse.warehouse import query, warehouse_id

READ = ("USE SCHEMA", "SELECT")
WRITE = (*READ, "MODIFY")

ROLES = {
    "none": {},
    "analyst": {"gold": READ},
    "pii_reader": {"silver": READ, "gold": READ},
    "data_engineer": {"bronze": WRITE, "silver": WRITE, "gold": WRITE},
    # Compte d'Airflow : dépose les fichiers et construit gold. Bronze et silver sont écrits par les
    # jobs, qu'il peut seulement lancer. Il ne lit donc jamais un nom en clair.
    "orchestrator": {
        "landing": ("USE SCHEMA", "READ VOLUME", "WRITE VOLUME"),
        "silver": READ,
        "gold": (*WRITE, "CREATE TABLE", "APPLY TAG"),
    },
}
HUMAN_ROLES = ("none", "analyst", "pii_reader", "data_engineer")
# Lire en clair est une habilitation distincte du droit de lire la table.
CLEAR_TEXT_ROLES = ("pii_reader",)

TEST_IDENTITY = "mm-role-test"
SECRET_LIFETIME = timedelta(hours=1)


def _privileges_by_schema() -> dict[str, list[str]]:
    """Tous les droits qu'un rôle peut donner, pour pouvoir tous les retirer."""
    grantable: dict[str, dict[str, None]] = {}
    for schemas in ROLES.values():
        for schema, privileges in schemas.items():
            grantable.setdefault(schema, {}).update(dict.fromkeys(privileges))
    return {schema: list(privileges) for schema, privileges in grantable.items()}


def role_statements(catalog: str, principal: str, role: str) -> list[str]:
    """Remplace les droits du compte par ceux du rôle. Rejouable."""
    if not re.fullmatch(r"[\w.+@-]+", principal):
        raise ValueError(f"nom de compte invalide : {principal}")
    readers = f"`{catalog}`.`{GOVERNANCE_SCHEMA}`.`pii_readers`"
    # Tout retirer d'abord : un compte ne garde aucun droit de son rôle précédent.
    statements = [f"DELETE FROM {readers} WHERE principal = {quote(principal)}"]
    statements += [
        f"REVOKE {', '.join(privileges)} ON SCHEMA `{catalog}`.`{schema}` FROM `{principal}`"
        for schema, privileges in _privileges_by_schema().items()
    ]
    if ROLES[role]:
        statements.append(f"GRANT USE CATALOG ON CATALOG `{catalog}` TO `{principal}`")
    statements += [
        f"GRANT {', '.join(privileges)} ON SCHEMA `{catalog}`.`{schema}` TO `{principal}`"
        for schema, privileges in ROLES[role].items()
    ]
    if role in CLEAR_TEXT_ROLES:
        statements.append(f"INSERT INTO {readers} VALUES ({quote(principal)})")
    return statements


def assign(client: WorkspaceClient, catalog: str, principal: str, role: str) -> None:
    warehouse = warehouse_id(client)
    for statement in role_statements(catalog, principal, role):
        query(client, warehouse, statement)


def demonstrate(client: WorkspaceClient, catalog: str) -> None:
    """Interroge les tables avec un vrai second compte, sous chaque rôle.

    Le secret du compte de test reste en mémoire et il est supprimé à la fin, comme ses droits.
    """
    identity = next(
        iter(client.service_principals.list(filter=f'displayName eq "{TEST_IDENTITY}"')), None
    )
    if identity is None:
        raise RuntimeError(f"créer d'abord l'identité technique {TEST_IDENTITY}")
    warehouse = warehouse_id(client)
    secret = client.service_principal_secrets_proxy.create(
        identity.id, lifetime=f"{int(SECRET_LIFETIME.total_seconds())}s"
    )
    try:
        tester = WorkspaceClient(
            host=client.config.host,
            client_id=identity.application_id,
            client_secret=secret.secret,
            auth_type="oauth-m2m",
        )
        for role in HUMAN_ROLES:
            assign(client, catalog, identity.application_id, role)
            print(f"\nRôle {role}")
            for label, statement in _probes(catalog).items():
                print(f"  {label:<22} {_attempt(tester, warehouse, statement)}")
    finally:
        client.service_principal_secrets_proxy.delete(identity.id, secret.id)
        assign(client, catalog, identity.application_id, "none")


def _probes(catalog: str) -> dict[str, str]:
    first = "ORDER BY customer_id LIMIT 1"
    columns = "first_name, last_name, phone_number"
    return {
        "bronze.customers": f"SELECT {columns} FROM `{catalog}`.bronze.customers {first}",
        "silver.customers": f"SELECT {columns} FROM `{catalog}`.silver.customers {first}",
        "gold.dim_customer": (
            f"SELECT customer_id, age_band FROM `{catalog}`.gold.dim_customer {first}"
        ),
        "liste des habilités": f"SELECT count(*) FROM `{catalog}`.governance.pii_readers",
    }


def _attempt(client: WorkspaceClient, warehouse: str, statement: str) -> str:
    try:
        return " | ".join(str(value) for value in query(client, warehouse, statement)[0])
    except RuntimeError as error:
        if "INSUFFICIENT_PERMISSIONS" in str(error):
            return "accès refusé"
        raise


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="manage-access", description=__doc__)
    parser.add_argument("--catalog", default="workspace")
    parser.add_argument("--profile", help="profil de connexion Databricks")
    commands = parser.add_subparsers(dest="command", required=True)
    grant = commands.add_parser("grant", help="remplace les droits d'un compte par ceux d'un rôle")
    grant.add_argument("principal", help="adresse d'un utilisateur ou application_id")
    grant.add_argument("role", choices=ROLES)
    commands.add_parser("demo", help="prouve l'effet de chaque rôle avec l'identité de test")
    args = parser.parse_args(argv)

    client = WorkspaceClient(profile=args.profile)
    if args.command == "grant":
        assign(client, args.catalog, args.principal, args.role)
        print(f"{args.principal} : rôle {args.role}")
    else:
        demonstrate(client, args.catalog)


if __name__ == "__main__":
    main()
