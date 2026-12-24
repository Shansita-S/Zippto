from __future__ import annotations

import urllib.request
import zipfile
from pathlib import Path

DATA_URL = (
    "https://d2ufls9ug2ki79.cloudfront.net/uploaded/"
    "1797833337810-zippto_night_owl_v1.1.zip"
)


def download_and_extract(project_root: Path) -> Path:
    raw_dir = project_root / "data" / "raw"
    source_dir = raw_dir / "source"
    raw_dir.mkdir(parents=True, exist_ok=True)
    source_dir.mkdir(parents=True, exist_ok=True)
    archive = raw_dir / "zippto_night_owl_v1.1.zip"
    if not archive.is_file():
        urllib.request.urlretrieve(DATA_URL, archive)
    root = source_dir.resolve()
    with zipfile.ZipFile(archive) as dataset:
        for member in dataset.infolist():
            target = (source_dir / member.filename).resolve()
            if target != root and root not in target.parents:
                raise ValueError(f"Unsafe path in source archive: {member.filename}")
        dataset.extractall(source_dir)
    return source_dir


if __name__ == "__main__":
    root_dir = Path(__file__).resolve().parents[1]
    print(download_and_extract(root_dir))
