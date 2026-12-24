"""MERGE Delta : le mécanisme qui rend chaque chargement rejouable."""

from collections.abc import Sequence

from pyspark.sql import DataFrame

SOURCE_VIEW = "merge_source"


def merge_statement(target: str, keys: Sequence[str], newer_column: str | None = None) -> str:
    """Insère les clés absentes. Avec `newer_column`, met aussi à jour les lignes plus anciennes."""
    if not keys:
        raise ValueError("un MERGE exige au moins une clé")
    condition = " AND ".join(f"t.`{key}` = s.`{key}`" for key in keys)
    update = (
        f"WHEN MATCHED AND s.`{newer_column}` > t.`{newer_column}` THEN UPDATE SET * "
        if newer_column
        else ""
    )
    return (
        f"MERGE INTO {target} AS t USING {SOURCE_VIEW} AS s ON {condition} "
        f"{update}WHEN NOT MATCHED THEN INSERT *"
    )


def merge(
    source: DataFrame, target: str, keys: Sequence[str], newer_column: str | None = None
) -> dict[str, int]:
    """Exécute le MERGE et renvoie les compteurs donnés par Delta."""
    source.createOrReplaceTempView(SOURCE_VIEW)
    result = source.sparkSession.sql(merge_statement(target, keys, newer_column)).first()
    return {
        "inserted": result["num_inserted_rows"],
        "updated": result["num_updated_rows"],
    }
