import pytest

from mobile_money.generator import schemas
from mobile_money.lakehouse import tables
from mobile_money.lakehouse.merge import merge_statement

SQL_TYPES = {
    "string": "STRING",
    "int64": "BIGINT",
    "date32[day]": "DATE",
    "timestamp[us, tz=UTC]": "TIMESTAMP",
}


@pytest.mark.parametrize(
    ("table", "schema"),
    [
        (tables.BRONZE_TRANSACTIONS, schemas.TRANSACTIONS),
        (tables.BRONZE_AGENTS, schemas.AGENTS),
        (tables.BRONZE_CUSTOMERS, schemas.CUSTOMERS),
    ],
)
def test_bronze_matches_generated_files(table, schema):
    generated = {field.name: SQL_TYPES[str(field.type)] for field in schema}
    delivered = dict(list(table.columns.items())[: len(generated)])
    assert delivered == generated


def test_every_table_has_comment_and_classification():
    statements = tables.setup_statements("cat")
    for table in tables.ALL_TABLES:
        name = table.full_name("cat")
        assert table.comment
        assert table.classification in {tables.PERSONAL, tables.INTERNAL, tables.PUBLIC}
        assert any(s.startswith(f"CREATE TABLE IF NOT EXISTS {name} (") for s in statements)
        assert any(s.startswith(f"ALTER TABLE {name} SET TAGS") for s in statements)


def test_setup_never_drops_or_replaces():
    assert not [s for s in tables.setup_statements("cat") if "DROP" in s or "REPLACE" in s]


def test_insert_only_merge_never_updates():
    statement = merge_statement("t1", ["a", "b"])
    assert "ON t.`a` = s.`a` AND t.`b` = s.`b`" in statement
    assert "UPDATE" not in statement
    assert "DELETE" not in statement


def test_merge_updates_only_older_rows():
    assert "WHEN MATCHED AND s.`day` > t.`day` THEN UPDATE SET *" in merge_statement(
        "t1", ["id"], "day"
    )


def test_merge_requires_a_key():
    with pytest.raises(ValueError, match="clé"):
        merge_statement("t1", [])
