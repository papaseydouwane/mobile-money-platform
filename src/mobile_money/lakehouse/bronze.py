"""Bronze : copie fidèle des fichiers, sans transformation."""

import datetime as dt

from pyspark.sql import DataFrame, SparkSession
from pyspark.sql import functions as F

from mobile_money.lakehouse.merge import merge
from mobile_money.lakehouse.tables import BRONZE_TABLES, Table, landing_root

# Une ligne de fichier est identifiée par sa position, pas par transaction_id : les doublons
# bruts doivent être conservés. La date accélère la recherche des lignes déjà chargées.
BRONZE_KEYS = ("ingestion_date", "_source_file", "_source_row")


def read_landing(
    spark: SparkSession, root: str, table: Table, start: dt.date, end: dt.date
) -> DataFrame:
    """Lit les fichiers d'une période. Échoue si le fichier d'un jour manque."""
    days = [start + dt.timedelta(days=n) for n in range((end - start).days + 1)]
    if not days:
        raise ValueError("la date de fin précède la date de début")
    paths = [f"{root}/{table.name}/ingestion_date={day.isoformat()}" for day in days]
    files = spark.read.option("basePath", f"{root}/{table.name}").parquet(*paths)
    relative_path = F.regexp_extract("_metadata.file_path", r"([^/]+/ingestion_date=[^/]+/.+)$", 1)
    return files.select(
        *[name for name in table.columns if not name.startswith("_") and name != "ingestion_date"],
        F.col("ingestion_date").cast("date").alias("ingestion_date"),
        relative_path.alias("_source_file"),
        F.col("_metadata.row_index").alias("_source_row"),
        F.current_timestamp().alias("_ingested_at"),
    )


def load_bronze(
    spark: SparkSession, catalog: str, start: dt.date, end: dt.date
) -> dict[str, dict[str, int]]:
    root = landing_root(catalog)
    return {
        table.name: merge(
            read_landing(spark, root, table, start, end), table.full_name(catalog), BRONZE_KEYS
        )
        for table in BRONZE_TABLES
    }
