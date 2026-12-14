#!/usr/bin/env python3
"""Build the Windows distribution and companion asset archives."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

from release_layout import ARCHIVE_NAMES, ASSET_TAG, SEED_DATABASE, WINDOWS, managed_group


CHECKOUT = Path(__file__).resolve().parents[1]
CODE_DIRECTORIES = {"docs", "server", "www"}
CODE_FILES = {"Choi_Ngay.bat", "README.md", "data/advertise_host.txt"}
ASSET_DIRECTORIES = ("runtime/python", "www/assets", "www/rez", "data/xmlpack")
DIRECT_ASSETS = ("data/fileList_unpacked.xml", SEED_DATABASE)
REQUIRED_ASSETS = ("runtime/python/python.exe", *DIRECT_ASSETS)
ARCHIVE_SIZE_LIMIT = 2 * 1024**3


def tracked_code() -> list[str]:
    tracked = subprocess.check_output(["git", "ls-files", "-z"], cwd=CHECKOUT)
    paths = []
    for entry in tracked.split(b"\0"):
        if not entry:
            continue
        name = os.fsdecode(entry)
        parts = name.split("/")
        if name not in CODE_FILES and parts[0] not in CODE_DIRECTORIES:
            continue
        if managed_group(name) is None and not any(part.startswith(".") for part in parts):
            paths.append(name)
    return paths


def asset_files(source: Path) -> dict[str, dict[str, Path]]:
    assets: dict[str, dict[str, Path]] = {name: {} for name in ARCHIVE_NAMES}
    directories = [source / name for name in ASSET_DIRECTORIES]
    direct_files = [source / name for name in DIRECT_ASSETS]

    html5 = source / "www/html5"
    if not html5.parent.is_symlink() and not html5.is_symlink() and html5.is_dir():
        for child in html5.iterdir():
            if child.name == "assets" or child.name.startswith(("assets_m", "vendor_m")):
                directories.append(child)
            elif child.name.endswith(("_catalog.json", "_manifest.json")):
                direct_files.append(child)

    for directory in directories:
        if directory.parent.is_symlink() or directory.is_symlink() or not directory.is_dir():
            continue
        for path in directory.rglob("*"):
            if not path.is_symlink() and path.is_file():
                name = path.relative_to(source).as_posix()
                group = managed_group(name)
                if group and not any(part.startswith(".") for part in name.split("/")):
                    assets[group][name] = path

    has_catalog = False
    for path in direct_files:
        if not path.parent.is_symlink() and not path.is_symlink() and path.is_file():
            name = path.relative_to(source).as_posix()
            group = managed_group(name)
            if group and not path.name.startswith("."):
                assets[group][name] = path
                if name.endswith("_catalog.json"):
                    has_catalog = True

    missing = [name for name in REQUIRED_ASSETS if name not in assets[WINDOWS]]
    if not has_catalog:
        missing.append("www/html5/*_catalog.json")
    missing.extend(name for name, files in assets.items() if not files)
    if missing:
        raise ValueError("Incomplete release source. Missing inputs for " + ", ".join(missing))
    return assets


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def package(source: Path, output: Path) -> None:
    if output.is_symlink() or (output.exists() and (not output.is_dir() or any(output.iterdir()))):
        raise ValueError("The output must be a new or empty directory")

    groups = asset_files(source)
    groups[WINDOWS].update({name: CHECKOUT / name for name in tracked_code()})

    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".bangbang-release-", dir=output.parent) as temp:
        staging = Path(temp)
        archives = []
        checksums = []
        for name, files in groups.items():
            archive = staging / name
            with ZipFile(archive, "w", compression=ZIP_DEFLATED, compresslevel=3) as bundle:
                for member, path in sorted(files.items()):
                    if path.is_symlink() or not path.is_file():
                        raise ValueError(f"Expected a regular file: {path}")
                    bundle.write(path, arcname=member)
            size = archive.stat().st_size
            if size >= ARCHIVE_SIZE_LIMIT:
                raise ValueError(f"{name} reached the 2 GiB archive size limit")
            checksum = sha256(archive)
            archives.append({"name": name, "size": size, "sha256": checksum})
            checksums.append(f"{checksum}  {name}\n")

        manifest = {"tag": ASSET_TAG, "archives": archives}
        (staging / "release-assets.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        (staging / "SHA256SUMS.txt").write_text("".join(checksums), encoding="ascii")
        if output.is_dir():
            output.rmdir()
        staging.rename(output)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        type=Path,
        required=True,
        help="Pristine full installation with the original seed database. Do not use a played installation or personal save.",
    )
    parser.add_argument("--output", type=Path, required=True, help="New or empty output directory.")
    args = parser.parse_args()
    try:
        package(args.source.resolve(strict=True), args.output.absolute())
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"{parser.prog}: {exc}\n")


if __name__ == "__main__":
    main()
