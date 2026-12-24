"""Silver : contrôle, déduplication et fusion des données de bronze."""

import datetime as dt
from collections.abc import Sequence

from pyspark.sql import Column, DataFrame, SparkSession, Window
from pyspark.sql import functions as F

from mobile_money.lakehouse import tables
from mobile_money.lakehouse.merge import merge
from mobile_money.lakehouse.tables import Table

TRANSACTION_TYPES = ("deposit", "withdrawal", "transfer", "merchant_payment")
TRANSACTION_STATUSES = ("success", "failed")
ARRIVAL_ORDER = ("ingestion_date", "_source_file", "_source_row")


def _is_type(*types: str) -> Column:
    return F.coalesce(F.col("transaction_type").isin(*types), F.lit(False))


def _rejection_rules() -> dict[str, Column]:
    """Motif de rejet et condition. En SQL, comparer un null donne null : chaque règle le traite."""
    return {
        "missing_transaction_id": F.col("transaction_id").isNull(),
        "missing_customer_id": F.col("customer_id").isNull(),
        "unknown_type": ~_is_type(*TRANSACTION_TYPES),
        "unknown_status": ~F.coalesce(F.col("status").isin(*TRANSACTION_STATUSES), F.lit(False)),
        "invalid_amount": F.coalesce(F.col("amount_xof") <= 0, F.lit(True)),
        "invalid_fee": F.coalesce(F.col("fee_xof") < 0, F.lit(True)),
        "missing_occurred_at": F.col("occurred_at").isNull(),
        "occurred_after_delivery": F.to_date("occurred_at") > F.col("ingestion_date"),
        "missing_recipient": _is_type("transfer") & F.col("recipient_customer_id").isNull(),
        "missing_merchant": _is_type("merchant_payment") & F.col("merchant_id").isNull(),
    }


def with_rejection_reasons(bronze: DataFrame) -> DataFrame:
    """Ajoute la liste des motifs de rejet, vide pour une ligne valide."""
    reasons = F.array(
        *[F.when(condition, F.lit(reason)) for reason, condition in _rejection_rules().items()]
    )
    return bronze.withColumn("rejection_reasons", F.filter(reasons, lambda r: r.isNotNull()))


def keep_first(rows: DataFrame, keys: Sequence[str], order: Sequence[str | Column]) -> DataFrame:
    """Garde une ligne par clé, choisie par un ordre explicite, donc toujours la même."""
    window = Window.partitionBy(*keys).orderBy(*order)
    return rows.withColumn("_rank", F.row_number().over(window)).where("_rank = 1").drop("_rank")


def valid_transactions(bronze: DataFrame) -> DataFrame:
    valid = with_rejection_reasons(bronze).where(F.size("rejection_reasons") == 0)
    flagged = valid.withColumn(
        "is_agent_missing", _is_type("deposit", "withdrawal") & F.col("agent_id").isNull()
    )
    return _project(
        keep_first(flagged, ["transaction_id"], ARRIVAL_ORDER), tables.SILVER_TRANSACTIONS
    )


def rejected_transactions(bronze: DataFrame) -> DataFrame:
    rejected = with_rejection_reasons(bronze).where(F.size("rejection_reasons") > 0)
    return _project(rejected, tables.SILVER_TRANSACTIONS_REJECTED)


def agent_history(bronze: DataFrame) -> DataFrame:
    rows = keep_first(bronze, ["agent_id", "snapshot_date"], ARRIVAL_ORDER)
    return _project(rows, tables.SILVER_AGENTS)


def latest_customers(bronze: DataFrame) -> DataFrame:
    order = [F.col("snapshot_date").desc(), *ARRIVAL_ORDER]
    return _project(keep_first(bronze, ["customer_id"], order), tables.SILVER_CUSTOMERS)


def _project(rows: DataFrame, table: Table) -> DataFrame:
    """Aligne les colonnes sur la table cible."""
    return rows.withColumn("_processed_at", F.current_timestamp()).select(*table.columns)


def load_silver(
    spark: SparkSession, catalog: str, start: dt.date, end: dt.date
) -> dict[str, dict[str, int]]:
    def bronze(table: Table) -> DataFrame:
        in_period = F.col("ingestion_date").between(F.lit(start), F.lit(end))
        return spark.table(table.full_name(catalog)).where(in_period)

    def load(rows: DataFrame, table: Table, keys: Sequence[str], newer: str | None = None):
        return merge(rows, table.full_name(catalog), keys, newer)

    transactions = bronze(tables.BRONZE_TRANSACTIONS)
    return {
        "transactions": load(
            valid_transactions(transactions), tables.SILVER_TRANSACTIONS, ["transaction_id"]
        ),
        "transactions_rejected": load(
            rejected_transactions(transactions),
            tables.SILVER_TRANSACTIONS_REJECTED,
            ["_source_file", "_source_row"],
        ),
        "agents": load(
            agent_history(bronze(tables.BRONZE_AGENTS)),
            tables.SILVER_AGENTS,
            ["agent_id", "snapshot_date"],
        ),
        # Un rejeu ancien ne doit pas écraser un état plus récent.
        "customers": load(
            latest_customers(bronze(tables.BRONZE_CUSTOMERS)),
            tables.SILVER_CUSTOMERS,
            ["customer_id"],
            "snapshot_date",
        ),
    }
