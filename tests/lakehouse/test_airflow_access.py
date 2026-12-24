from mobile_money.lakehouse.access import role_statements
from mobile_money.lakehouse.airflow_access import local_secrets, read_env, update_env


def test_env_update_keeps_other_lines(tmp_path):
    env = tmp_path / ".env"
    env.write_text("# note\nKEEP=1\nSECRET=old\n", encoding="utf-8")
    update_env(env, {"SECRET": "new", "ADDED": "a=b"})
    assert env.read_text(encoding="utf-8") == "# note\nKEEP=1\nSECRET=new\nADDED=a=b\n"
    assert read_env(env)["ADDED"] == "a=b"


def test_local_secrets_are_drawn_once():
    first = local_secrets({})
    assert len(set(first.values())) == 4
    assert local_secrets(first) == {}


def test_orchestrator_never_writes_bronze_or_silver_nor_reads_clear_text():
    granted = [
        s for s in role_statements("cat", "app-id", "orchestrator") if s.startswith(("GR", "INS"))
    ]
    assert not any("`bronze`" in s or "pii_readers" in s for s in granted)
    assert [s for s in granted if "`silver`" in s] == [
        "GRANT USE SCHEMA, SELECT ON SCHEMA `cat`.`silver` TO `app-id`"
    ]


def test_leaving_a_role_removes_every_right_it_gave():
    text = "\n".join(role_statements("cat", "app-id", "none"))
    for right in ("WRITE VOLUME", "CREATE TABLE", "MODIFY"):
        assert right in text
