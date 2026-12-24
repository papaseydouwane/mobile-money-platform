"""Commande `export-catalog-docs` : dictionnaire et lignage, lus dans Unity Catalog."""

import argparse
from collections.abc import Sequence
from itertools import groupby
from pathlib import Path

from databricks.sdk import WorkspaceClient

from mobile_money.lakehouse.warehouse import query, warehouse_id

SCHEMAS = ("bronze", "silver", "gold", "quality", "governance")
NOTICE = "<!-- Fichier généré par export-catalog-docs : ne pas modifier à la main. -->"

# Ce que chaque étape fait aux données : Unity Catalog connaît les liens, pas leur raison.
STEP_COMMENTS = {
    ("bronze", "silver"): "Typage, contrôles, déduplication ; noms et téléphones masqués.",
    ("silver", "gold"): "Modèle en étoile ; noms, téléphones et dates de naissance abandonnés.",
    ("gold", "gold"): "Clés des versions d'agents et agrégats quotidiens.",
}


def dictionary_page(columns: Sequence[Sequence[str | None]]) -> str:
    """Une ligne par colonne, dans l'ordre de la requête de `main`."""
    lines = [NOTICE, "", "# Dictionnaire de données", ""]
    for (schema, table, comment, level), rows in groupby(columns, key=lambda row: tuple(row[:4])):
        lines += [f"## {schema}.{table}", "", f"{comment} Classification : `{level}`.", ""]
        lines += [
            "| Colonne | Type | Description | Classification | Masquée |",
            "|---|---|---|---|---|",
        ]
        lines += [
            f"| `{name}` | {type_} | {text or ''} | {tag or ''} | {'oui' if mask else ''} |"
            for *_, name, type_, text, tag, mask in rows
        ]
        lines.append("")
    return "\n".join(lines)


def lineage_page(edges: Sequence[Sequence[str]]) -> str:
    """Liens entre tables : schéma et table source, schéma et table cible."""
    lines = [NOTICE, "", "# Lignage", "", "Liens enregistrés par Unity Catalog.", ""]
    lines += ["```mermaid", "flowchart LR"]
    lines += [f"    {a}.{b} --> {c}.{d}" for a, b, c, d in edges]
    lines += ["```", "", "| Passage | Transformation |", "|---|---|"]
    steps = sorted({(edge[0], edge[2]) for edge in edges}, key=list(STEP_COMMENTS).index)
    lines += [
        f"| {source} → {target} | {STEP_COMMENTS[source, target]} |" for source, target in steps
    ]
    return "\n".join([*lines, ""])


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="export-catalog-docs", description=__doc__)
    parser.add_argument("--catalog", default="workspace")
    parser.add_argument("--profile", help="profil de connexion Databricks")
    parser.add_argument("--output", type=Path, default=Path("docs"))
    args = parser.parse_args(argv)

    client = WorkspaceClient(profile=args.profile)
    warehouse = warehouse_id(client)
    info = f"`{args.catalog}`.information_schema"
    schemas = ", ".join(f"'{schema}'" for schema in SCHEMAS)
    columns = query(
        client,
        warehouse,
        f"""
        SELECT c.table_schema, c.table_name, t.comment, tt.tag_value,
               c.column_name, c.full_data_type, c.comment, ct.tag_value, m.mask_name
        FROM {info}.columns c
        JOIN {info}.tables t USING (table_schema, table_name)
        LEFT JOIN {info}.table_tags tt ON tt.tag_name = 'classification'
            AND tt.schema_name = c.table_schema AND tt.table_name = c.table_name
        LEFT JOIN {info}.column_tags ct ON ct.tag_name = 'classification'
            AND ct.schema_name = c.table_schema AND ct.table_name = c.table_name
            AND ct.column_name = c.column_name
        LEFT JOIN {info}.column_masks m ON m.table_schema = c.table_schema
            AND m.table_name = c.table_name AND m.column_name = c.column_name
        WHERE c.table_schema IN ({schemas})
        ORDER BY array_position(array({schemas}), c.table_schema), c.table_name, c.ordinal_position
        """,
    )
    edges = query(
        client,
        warehouse,
        f"""
        SELECT DISTINCT source_table_schema, source_table_name,
               target_table_schema, target_table_name
        FROM system.access.table_lineage
        WHERE source_table_catalog = '{args.catalog}' AND target_table_catalog = '{args.catalog}'
            AND source_table_schema IN ('bronze', 'silver', 'gold')
            AND target_table_schema IN ('silver', 'gold')
            AND source_table_full_name <> target_table_full_name
            AND concat(target_table_schema, '.', target_table_name) IN (
                SELECT concat(table_schema, '.', table_name) FROM {info}.tables)
        ORDER BY ALL
        """,
    )
    pages = {"data_dictionary.md": dictionary_page(columns), "lineage.md": lineage_page(edges)}
    for name, page in pages.items():
        (args.output / name).write_text(page, encoding="utf-8", newline="\n")
    print(f"{len(columns)} colonnes et {len(edges)} liens exportés dans {args.output}")


if __name__ == "__main__":
    main()
