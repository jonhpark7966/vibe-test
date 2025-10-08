"""Utility script to download and unpack the Stanford Cars dataset into the local data directory."""

from __future__ import annotations

import sys
import tarfile
import zipfile
from pathlib import Path

from kaggle.api.kaggle_api_extended import KaggleApi

DATASET_SLUG = "eduardo4jesus/stanford-cars-dataset"
DATA_DIR = Path(__file__).resolve().parent / "data"


def is_archive(path: Path) -> bool:
    if not path.is_file():
        return False
    suffixes = [s.lower() for s in path.suffixes]
    if not suffixes:
        return False
    return any(
        suffixes[-len(option) :] == list(option)
        for option in (
            [".zip"],
            [".tar"],
            [".tar", ".gz"],
            [".tgz"],
        )
    )


def extract_archive(path: Path) -> None:
    print(f"Extracting {path.name} ...")
    suffixes = [s.lower() for s in path.suffixes]

    if suffixes[-1:] == [".zip"]:
        with zipfile.ZipFile(path) as archive:
            archive.extractall(path.parent)
    elif suffixes[-2:] == [".tar", ".gz"] or suffixes[-1:] in {".tgz", ".tar"}:
        with tarfile.open(path) as archive:
            archive.extractall(path.parent)
    else:
        print(f"  - Skipping unsupported archive type: {path.name}")
        return

    # Remove the archive so we do not extract it again later.
    path.unlink(missing_ok=True)


def extract_nested_archives(root: Path) -> None:
    # Repeatedly look for archives so that nested archives get unpacked as well.
    while True:
        archives = [p for p in root.rglob("*") if is_archive(p)]
        if not archives:
            break
        for archive_path in archives:
            extract_archive(archive_path)


def remove_empty_directories(root: Path) -> None:
    # Clean up directories that became empty after extraction.
    for directory in sorted((p for p in root.rglob("*") if p.is_dir()), reverse=True):
        if not any(directory.iterdir()):
            directory.rmdir()


def download_dataset() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    api = KaggleApi()
    api.authenticate()

    print(f"Downloading dataset `{DATASET_SLUG}` into {DATA_DIR} ...")
    api.dataset_download_files(
        DATASET_SLUG,
        path=str(DATA_DIR),
        quiet=False,
        unzip=False,
    )

    print("Download complete. Extracting archives ...")
    extract_nested_archives(DATA_DIR)
    remove_empty_directories(DATA_DIR)
    print("Dataset is ready!")


def main() -> int:
    try:
        download_dataset()
    except Exception as exc:  # pylint: disable=broad-except
        print(f"[ERROR] {exc}")
        print("Check that Kaggle API credentials (~/.kaggle/kaggle.json) are configured correctly.")
        print("Also confirm that the dataset slug is still valid.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
