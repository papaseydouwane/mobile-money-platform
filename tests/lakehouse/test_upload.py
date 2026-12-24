import datetime as dt
import io
from types import SimpleNamespace

import pytest
from databricks.sdk.errors import NotFound

from mobile_money.lakehouse.upload import ContentChangedError, files_to_upload, upload


class FakeFiles:
    """Volume simulé : même interface que l'API Files."""

    def __init__(self):
        self.stored = {}

    def get_metadata(self, path):
        if path not in self.stored:
            raise NotFound(path)
        return SimpleNamespace(content_length=len(self.stored[path]))

    def download(self, path):
        return SimpleNamespace(contents=io.BytesIO(self.stored[path]))

    def upload(self, path, contents, overwrite):
        assert not overwrite
        self.stored[path] = contents.read()


@pytest.fixture
def landing(tmp_path):
    for entity in ("transactions", "agents", "customers", "fraud_labels"):
        for day in ("2026-11-01", "2026-11-02"):
            folder = tmp_path / entity / f"ingestion_date={day}"
            folder.mkdir(parents=True)
            (folder / "part-0000.parquet").write_bytes(f"{entity}{day}".encode())
    return tmp_path


def test_selects_period_and_ignores_fraud_labels(landing):
    day = dt.date(2026, 11, 2)
    names = [p.relative_to(landing).parts[0] for p in files_to_upload(landing, day, day)]
    assert sorted(names) == ["agents", "customers", "transactions"]
    assert len(files_to_upload(landing, None, None)) == 6


def test_second_upload_changes_nothing(landing):
    client = SimpleNamespace(files=FakeFiles())
    files = files_to_upload(landing, None, None)
    assert upload(client, landing, files, "/v") == {"uploaded": 6}
    assert upload(client, landing, files, "/v") == {"unchanged": 6}
    assert "/v/agents/ingestion_date=2026-11-01/part-0000.parquet" in client.files.stored


def test_changed_content_is_refused(landing):
    client = SimpleNamespace(files=FakeFiles())
    files = files_to_upload(landing, None, None)
    upload(client, landing, files, "/v")
    before = dict(client.files.stored)
    files[0].write_bytes(b"X" * len(files[0].read_bytes()))  # même taille, autre contenu
    with pytest.raises(ContentChangedError, match="contenu différent"):
        upload(client, landing, files, "/v")
    assert client.files.stored == before
