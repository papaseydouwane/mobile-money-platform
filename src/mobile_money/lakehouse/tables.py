"""Définition des tables : colonnes, commentaire et classification."""

from dataclasses import dataclass

PERSONAL = "personal"
INTERNAL = "internal"
PUBLIC = "public"

LANDING_SCHEMA = "landing"
LANDING_VOLUME = "files"

SCHEMA_COMMENTS = {
    LANDING_SCHEMA: "Fichiers déposés par l'opérateur, avant chargement.",
    "bronze": "Copie brute et immuable des fichiers reçus. Contient des données personnelles.",
    "silver": "Données typées, contrôlées et dédoublonnées.",
    "gold": "Modèle en étoile pour l'analyse, sans nom ni téléphone. Construit par dbt.",
    "quality": "Résultats des contrôles de qualité.",
}


@dataclass(frozen=True)
class Table:
    """Table gouvernée. `columns` associe chaque colonne à son type SQL."""

    schema: str
    name: str
    comment: str
    classification: str
    columns: dict[str, str]

    def full_name(self, catalog: str) -> str:
        return f"`{catalog}`.`{self.schema}`.`{self.name}`"


# Traçabilité : de quel fichier et de quelle ligne vient chaque enregistrement.
_SOURCE = {"ingestion_date": "DATE NOT NULL", "_source_file": "STRING NOT NULL",
           "_source_row": "BIGINT NOT NULL"}  # fmt: skip
_BRONZE_SOURCE = _SOURCE | {"_ingested_at": "TIMESTAMP NOT NULL"}

# Bronze accepte les valeurs nulles : c'est silver qui juge les données.
_TRANSACTION = {
    "transaction_id": "STRING",
    "transaction_type": "STRING",
    "status": "STRING",
    "amount_xof": "BIGINT",
    "fee_xof": "BIGINT",
    "customer_id": "STRING",
    "agent_id": "STRING",
    "recipient_customer_id": "STRING",
    "merchant_id": "STRING",
    "occurred_at": "TIMESTAMP",
}
_AGENT = {
    "snapshot_date": "DATE",
    "agent_id": "STRING",
    "first_name": "STRING",
    "last_name": "STRING",
    "phone_number": "STRING",
    "region": "STRING",
    "tier": "STRING",
    "status": "STRING",
    "opened_date": "DATE",
}
_CUSTOMER = {
    "snapshot_date": "DATE",
    "customer_id": "STRING",
    "first_name": "STRING",
    "last_name": "STRING",
    "phone_number": "STRING",
    "birth_date": "DATE",
    "region": "STRING",
    "kyc_level": "STRING",
    "status": "STRING",
    "signup_date": "DATE",
}


def _required(columns: dict[str, str], *optional: str) -> dict[str, str]:
    return {
        name: type_ if name in optional else f"{type_} NOT NULL" for name, type_ in columns.items()
    }


_PROCESSED = {"_processed_at": "TIMESTAMP NOT NULL"}

BRONZE_TRANSACTIONS = Table(
    "bronze",
    "transactions",
    "Transactions telles que reçues, doublons et retards compris. Une ligne par ligne de fichier.",
    PERSONAL,
    _TRANSACTION | _BRONZE_SOURCE,
)
BRONZE_AGENTS = Table(
    "bronze",
    "agents",
    "Photos quotidiennes des agents, telles que reçues.",
    PERSONAL,
    _AGENT | _BRONZE_SOURCE,
)
BRONZE_CUSTOMERS = Table(
    "bronze",
    "customers",
    "Photos quotidiennes des clients, telles que reçues.",
    PERSONAL,
    _CUSTOMER | _BRONZE_SOURCE,
)
# Les identifiants de clients restent des données personnelles : ils désignent une personne.
SILVER_TRANSACTIONS = Table(
    "silver",
    "transactions",
    "Transactions valides et dédoublonnées. Une ligne par transaction_id.",
    PERSONAL,
    _required(_TRANSACTION, "agent_id", "recipient_customer_id", "merchant_id")
    | {"is_agent_missing": "BOOLEAN NOT NULL"}
    | _SOURCE
    | _PROCESSED,
)
SILVER_TRANSACTIONS_REJECTED = Table(
    "silver",
    "transactions_rejected",
    "Transactions invalides, avec les motifs de rejet. Une ligne par ligne de fichier.",
    PERSONAL,
    _TRANSACTION | {"rejection_reasons": "ARRAY<STRING> NOT NULL"} | _SOURCE | _PROCESSED,
)
SILVER_AGENTS = Table(
    "silver",
    "agents",
    "Historique des agents. Une ligne par agent et par jour.",
    PERSONAL,
    _required(_AGENT) | _PROCESSED,
)
SILVER_CUSTOMERS = Table(
    "silver",
    "customers",
    "Dernier état connu des clients. Une ligne par client.",
    PERSONAL,
    _required(_CUSTOMER) | _PROCESSED,
)

QUALITY_RESULTS = Table(
    "quality",
    "check_results",
    "Historique des contrôles Soda. Une ligne par exécution et par contrôle.",
    INTERNAL,
    {
        "run_id": "STRING NOT NULL",
        "layer": "STRING NOT NULL",
        "table_name": "STRING NOT NULL",
        "check_name": "STRING NOT NULL",
        "outcome": "STRING NOT NULL",
        "measured_value": "DOUBLE",
        "period_start": "DATE NOT NULL",
        "period_end": "DATE NOT NULL",
        "checked_at": "TIMESTAMP NOT NULL",
    },
)

BRONZE_TABLES = (BRONZE_TRANSACTIONS, BRONZE_AGENTS, BRONZE_CUSTOMERS)
ALL_TABLES = (
    *BRONZE_TABLES,
    SILVER_TRANSACTIONS,
    SILVER_TRANSACTIONS_REJECTED,
    SILVER_AGENTS,
    SILVER_CUSTOMERS,
    QUALITY_RESULTS,
)


def landing_root(catalog: str) -> str:
    return f"/Volumes/{catalog}/{LANDING_SCHEMA}/{LANDING_VOLUME}"


def quote(text: str) -> str:
    return "'" + text.replace("\\", "\\\\").replace("'", "\\'") + "'"


def setup_statements(catalog: str) -> list[str]:
    """Ordres SQL rejouables qui créent schémas, volume et tables."""
    statements = [
        f"CREATE SCHEMA IF NOT EXISTS `{catalog}`.`{schema}` COMMENT {quote(comment)}"
        for schema, comment in SCHEMA_COMMENTS.items()
    ]
    statements.append(
        f"CREATE VOLUME IF NOT EXISTS `{catalog}`.`{LANDING_SCHEMA}`.`{LANDING_VOLUME}` "
        f"COMMENT {quote('Fichiers Parquet, une partition par jour de livraison.')}"
    )
    for table in ALL_TABLES:
        columns = ", ".join(f"`{name}` {type_}" for name, type_ in table.columns.items())
        name = table.full_name(catalog)
        statements.append(
            f"CREATE TABLE IF NOT EXISTS {name} ({columns}) COMMENT {quote(table.comment)}"
        )
        statements.append(
            f"ALTER TABLE {name} SET TAGS ('classification' = {quote(table.classification)})"
        )
    return statements
