import pytest

from mobile_money.lakehouse import tables
from mobile_money.lakehouse.access import ROLES, role_statements
from mobile_money.lakehouse.catalog_docs import dictionary_page, lineage_page
from mobile_money.lakehouse.columns import COLUMNS, describe
from mobile_money.lakehouse.governance import MASKS, CurrentState, column_statements


def _all_columns():
    return [(table, column) for table in tables.ALL_TABLES for column in table.columns]


def test_every_column_is_described_and_none_is_unused():
    levels = {tables.PERSONAL, tables.INTERNAL, tables.PUBLIC}
    for table, column in _all_columns():
        comment, classification = describe(table, column)
        assert comment
        assert classification in levels
    assert set(COLUMNS) <= {column for _, column in _all_columns()}


def test_a_table_is_personal_when_one_of_its_columns_is():
    for table in tables.ALL_TABLES:
        has_personal = any(describe(table, c)[1] == tables.PERSONAL for c in table.columns)
        assert (table.classification == tables.PERSONAL) == has_personal


def _statements(state):
    return [s for table in tables.ALL_TABLES for s in column_statements("cat", table, state)]


def test_masks_cover_silver_people_but_never_bronze():
    masks = [s for s in _statements(CurrentState()) if "SET MASK" in s]
    assert len(masks) == 2 * len(MASKS)
    assert all("`silver`" in statement for statement in masks)


def test_masks_are_applied_before_anything_else():
    statements = column_statements("cat", tables.SILVER_CUSTOMERS, CurrentState())
    assert all("SET MASK" in statement for statement in statements[: len(MASKS)])


def test_nothing_to_do_once_applied():
    keys = {(t.schema, t.name, c): describe(t, c) for t, c in _all_columns()}
    state = CurrentState(
        comments={key: value[0] for key, value in keys.items()},
        classifications={key: value[1] for key, value in keys.items()},
        masks={key: "mask" for key in keys},
    )
    assert _statements(state) == []


def _granted(role):
    return [s for s in role_statements("cat", "a@b.sn", role) if s.startswith(("GRANT", "INSERT"))]


def test_analyst_only_reads_gold():
    text = "\n".join(_granted("analyst"))
    assert "`gold`" in text
    assert not any(word in text for word in ("bronze", "silver", "MODIFY", "pii_readers"))


def test_only_pii_reader_gets_clear_text():
    clear = {role for role in ROLES if any("pii_readers" in s for s in _granted(role))}
    assert clear == {"pii_reader"}


def test_previous_rights_are_always_removed_first():
    for role in ROLES:
        statements = role_statements("cat", "a@b.sn", role)
        assert statements[0].startswith("DELETE FROM")
        assert all(s.startswith("REVOKE") for s in statements[1:4])


@pytest.mark.parametrize("principal", ["a` TO `b", "x'; DROP", ""])
def test_unsafe_principal_is_rejected(principal):
    with pytest.raises(ValueError, match="invalide"):
        role_statements("cat", principal, "analyst")


def test_pages_show_masks_and_links():
    row = ["silver", "agents", "Agents.", "personal"]
    page = dictionary_page([[*row, "phone_number", "string", "Tél.", "personal", "mask_phone"]])
    assert "| `phone_number` | string | Tél. | personal | oui |" in page
    page = lineage_page([["silver", "agents", "gold", "dim_agent"]])
    assert "silver.agents --> gold.dim_agent" in page
    assert "silver → gold" in page
