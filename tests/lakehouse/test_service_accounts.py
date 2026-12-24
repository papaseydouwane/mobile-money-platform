from types import SimpleNamespace

import pytest

from mobile_money.lakehouse.ci_access import CI_CATALOG, access_statements
from mobile_money.lakehouse.service_accounts import renew_secret


class FakeSecrets:
    def __init__(self):
        self.active = {"old": "old-value"}

    def list(self, account_id):
        return [SimpleNamespace(id=secret_id) for secret_id in self.active]

    def create(self, account_id, lifetime):
        self.active["new"] = "new-value"
        return SimpleNamespace(id="new", secret="new-value")

    def delete(self, account_id, secret_id):
        del self.active[secret_id]


@pytest.fixture
def secrets():
    return FakeSecrets()


def _renew(secrets, store):
    client = SimpleNamespace(service_principal_secrets_proxy=secrets)
    renew_secret(client, SimpleNamespace(id="account"), store)


def test_old_secret_is_removed_once_the_new_one_is_stored(secrets):
    stored = []
    _renew(secrets, stored.append)
    assert stored == ["new-value"]
    assert list(secrets.active) == ["new"]


def test_old_secret_still_works_when_storing_fails(secrets):
    def fail(_):
        raise OSError("disque plein")

    with pytest.raises(OSError, match="disque"):
        _renew(secrets, fail)
    assert list(secrets.active) == ["old"]


def test_ci_only_writes_in_its_own_catalog():
    grants = [s for s in access_statements("workspace", "app-id") if s.startswith("GRANT")]
    outside = [s for s in grants if CI_CATALOG not in s]
    assert outside == [
        "GRANT USE CATALOG ON CATALOG `workspace` TO `app-id`",
        "GRANT USE SCHEMA, SELECT ON SCHEMA `workspace`.`silver` TO `app-id`",
    ]
