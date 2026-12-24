"""Vérifie le contenu suivi par Git, tel qu'il serait publié."""

import subprocess

import pytest

FORBIDDEN = {
    "adresse d'un workspace": "dbc-[0-9a-f]{8}-[0-9a-f]{4}",
    "SQL warehouse": "/sql/1[.]0/warehouses/[0-9a-f]{16}",
    "jeton Databricks": "dapi[0-9a-f]{32}",
    "secret Databricks": "dose[0-9a-f]{32}",
}


def _git(*arguments: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *arguments], capture_output=True, encoding="utf-8")


@pytest.mark.parametrize("label", FORBIDDEN)
def test_no_secret_nor_workspace_address_is_tracked(label):
    # `--cached` lit l'index de Git, pas les fichiers du disque, qui peuvent contenir l'adresse.
    found = _git("grep", "--cached", "--name-only", "-E", FORBIDDEN[label])
    # Git renvoie 1 quand rien ne correspond, 0 quand une fuite existe, plus en cas d'erreur.
    assert (found.returncode, found.stdout) == (1, "")


def test_private_files_are_ignored():
    private = [".env", "data/landing/x.parquet", "report/mobile_money.Report/.pbi/cache.abf"]
    assert _git("check-ignore", *private).stdout.splitlines() == private
