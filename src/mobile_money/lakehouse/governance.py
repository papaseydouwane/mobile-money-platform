"""Masques, descriptions et classification des colonnes, appliqués à chaque exécution du job."""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from pyspark.sql import SparkSession

from mobile_money.lakehouse import tables
from mobile_money.lakehouse.columns import describe
from mobile_money.lakehouse.tables import ALL_TABLES, Table, quote

GOVERNANCE_SCHEMA = "governance"
PARALLEL_TABLES = 4

# Bronze n'est volontairement pas masqué : un chargement lancé par un compte non habilité
# copierait des valeurs masquées en silver, sans erreur. Il est protégé par l'absence de droits.
MASKED_TABLES = (tables.SILVER_AGENTS, tables.SILVER_CUSTOMERS)
MASKS = {"first_name": "mask_name", "last_name": "mask_name", "phone_number": "mask_phone"}


@dataclass(frozen=True)
class CurrentState:
    """Ce que Unity Catalog connaît déjà, par (schéma, table, colonne)."""

    comments: dict[tuple[str, str, str], str | None] = field(default_factory=dict)
    classifications: dict[tuple[str, str, str], str] = field(default_factory=dict)
    masks: dict[tuple[str, str, str], str] = field(default_factory=dict)


def mask_statements(catalog: str) -> list[str]:
    """Table des habilitations et fonctions de masquage.

    Free Edition n'a que des groupes locaux, que Unity Catalog ne reconnaît pas : l'habilitation
    est donc portée par une table. La fonction la lit avec les droits de son propriétaire, si bien
    que les utilisateurs n'ont pas besoin d'y accéder.
    """
    schema = f"`{catalog}`.`{GOVERNANCE_SCHEMA}`"
    allowed = (
        f"EXISTS (SELECT 1 FROM {schema}.`pii_readers` AS r WHERE r.principal = current_user())"
    )
    return [
        f"CREATE SCHEMA IF NOT EXISTS {schema} COMMENT 'Habilitations et fonctions de masquage.'",
        f"CREATE TABLE IF NOT EXISTS {schema}.`pii_readers` ("
        "`principal` STRING NOT NULL COMMENT 'Compte autorisé à lire noms et téléphones en clair.'"
        ") COMMENT 'Comptes habilités à lire les données personnelles en clair.'",
        f"ALTER TABLE {schema}.`pii_readers` SET TAGS ('classification' = 'personal')",
        f"ALTER TABLE {schema}.`pii_readers` ALTER COLUMN `principal` "
        "SET TAGS ('classification' = 'personal')",
        f"CREATE OR REPLACE FUNCTION {schema}.`mask_phone`(value STRING) RETURNS STRING "
        f"RETURN CASE WHEN {allowed} THEN value "
        "ELSE concat(left(value, 6), '*****', right(value, 2)) END",
        f"CREATE OR REPLACE FUNCTION {schema}.`mask_name`(value STRING) RETURNS STRING "
        f"RETURN CASE WHEN {allowed} THEN value ELSE concat(left(value, 1), '***') END",
    ]


def column_statements(catalog: str, table: Table, state: CurrentState) -> list[str]:
    """Seulement ce qui diffère : un second passage ne lance aucun ordre."""
    statements = []
    for column in table.columns:
        key = (table.schema, table.name, column)
        comment, classification = describe(table, column)
        alter = f"ALTER TABLE {table.full_name(catalog)} ALTER COLUMN `{column}`"
        # Le masque passe en premier : une interruption ne doit pas laisser de donnée en clair.
        if table in MASKED_TABLES and column in MASKS and key not in state.masks:
            function = f"`{catalog}`.`{GOVERNANCE_SCHEMA}`.`{MASKS[column]}`"
            statements.insert(0, f"{alter} SET MASK {function}")
        if state.comments.get(key) != comment:
            statements.append(f"{alter} COMMENT {quote(comment)}")
        if state.classifications.get(key) != classification:
            statements.append(f"{alter} SET TAGS ('classification' = {quote(classification)})")
    return statements


def read_state(spark: SparkSession, catalog: str) -> CurrentState:
    def mapping(query: str) -> dict:
        return {(row[0], row[1], row[2]): row[3] for row in spark.sql(query).collect()}

    source = f"`{catalog}`.information_schema"
    return CurrentState(
        comments=mapping(
            f"SELECT table_schema, table_name, column_name, comment FROM {source}.columns"
        ),
        classifications=mapping(
            f"SELECT schema_name, table_name, column_name, tag_value FROM {source}.column_tags "
            "WHERE tag_name = 'classification'"
        ),
        masks=mapping(
            f"SELECT table_schema, table_name, column_name, mask_name FROM {source}.column_masks"
        ),
    )


def apply_governance(spark: SparkSession, catalog: str) -> int:
    """Applique masques, descriptions et tags. Renvoie le nombre de colonnes corrigées."""
    for statement in mask_statements(catalog):
        spark.sql(statement)
    state = read_state(spark, catalog)

    def apply(table: Table) -> int:
        statements = column_statements(catalog, table, state)
        for statement in statements:
            spark.sql(statement)
        return len(statements)

    # Une file par table : deux modifications simultanées d'une même table entreraient en conflit.
    with ThreadPoolExecutor(PARALLEL_TABLES) as pool:
        return sum(pool.map(apply, ALL_TABLES))
