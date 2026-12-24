"""Commande `upload-landing` : dépose les fichiers locaux dans le volume Unity Catalog."""

import argparse
import datetime as dt
import io
from collections import Counter
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from databricks.sdk import WorkspaceClient
from databricks.sdk.errors import NotFound

from mobile_money.lakehouse.tables import BRONZE_TABLES, landing_root

# Assez pour aller vite sans saturer la connexion ni l'API.
PARALLEL_UPLOADS = 4


class ContentChangedError(RuntimeError):
    """Un fichier déjà livré a un contenu local différent."""


def files_to_upload(landing: Path, start: dt.date | None, end: dt.date | None) -> list[Path]:
    """Fichiers de la période, limités aux jeux de données chargés en bronze."""
    selected = []
    for table in BRONZE_TABLES:
        for path in sorted(landing.glob(f"{table.name}/ingestion_date=*/*.parquet")):
            day = dt.date.fromisoformat(path.parent.name.split("=", 1)[1])
            if (start is None or day >= start) and (end is None or day <= end):
                selected.append(path)
    return selected


def upload_file(client: WorkspaceClient, path: Path, target: str) -> str:
    """Envoie un fichier absent. Refuse de remplacer un contenu différent.

    Bronze ignore les lignes déjà chargées : remplacer un fichier livré ferait diverger le volume
    et la table sans aucune erreur visible.
    """
    content = path.read_bytes()
    try:
        size = client.files.get_metadata(target).content_length
    except NotFound:
        client.files.upload(target, io.BytesIO(content), overwrite=False)
        return "uploaded"
    if size != len(content) or client.files.download(target).contents.read() != content:
        raise ContentChangedError(f"{target} existe déjà avec un contenu différent")
    return "unchanged"


def upload(client: WorkspaceClient, landing: Path, files: Sequence[Path], root: str) -> Counter:
    def send(path: Path) -> str:
        return upload_file(client, path, f"{root}/{path.relative_to(landing).as_posix()}")

    with ThreadPoolExecutor(PARALLEL_UPLOADS) as pool:
        return Counter(pool.map(send, files))


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="upload-landing", description=__doc__)
    parser.add_argument("--start", type=dt.date.fromisoformat, help="premier jour")
    parser.add_argument("--end", type=dt.date.fromisoformat, help="dernier jour inclus")
    parser.add_argument("--landing", type=Path, default=Path("data/landing"))
    parser.add_argument("--catalog", default="workspace")
    parser.add_argument("--profile", help="profil de connexion Databricks")
    args = parser.parse_args(argv)

    files = files_to_upload(args.landing, args.start, args.end)
    if not files:
        parser.error(f"aucun fichier à envoyer dans {args.landing}")
    client = WorkspaceClient(profile=args.profile)
    counts = upload(client, args.landing, files, landing_root(args.catalog))
    print(" ".join(f"{status}={count}" for status, count in sorted(counts.items())))


if __name__ == "__main__":
    main()
