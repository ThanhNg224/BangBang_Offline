"""Populate a BangBang Offline development checkout from its pinned release."""

import argparse
from contextlib import ExitStack, suppress
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import stat
import sys
from tempfile import NamedTemporaryFile
from urllib.error import URLError
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

from release_layout import ARCHIVE_NAMES, SEED_DATABASE, WINDOWS, managed_group

ROOT = Path(__file__).resolve().parents[1]
RELEASES = "https://github.com/ThanhNg224/BangBang_Offline/releases/download"
REQUIRED = {"runtime/python/python.exe", SEED_DATABASE, "data/fileList_unpacked.xml"}


def read_manifest(root):
    manifest = json.loads((root / "release-assets.json").read_text(encoding="utf-8"))
    tag = manifest["tag"]
    archives = manifest["archives"]
    if not re.fullmatch(r"[A-Za-z0-9._-]+", tag) or tag in (".", ".."):
        raise ValueError("Invalid release tag")
    if tuple(entry["name"] for entry in archives) != ARCHIVE_NAMES:
        raise ValueError("Invalid release archive list")
    for entry in archives:
        if not 0 < entry["size"] < 2**31 or not re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]):
            raise ValueError(f"Invalid archive metadata for {entry['name']}")
    return tag, archives


def verified(path, entry):
    if not path.is_file() or path.stat().st_size != entry["size"]:
        return False
    digest = sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest() == entry["sha256"]


def fetch(entry, tag, archive_dir, cache):
    name = entry["name"]
    if archive_dir is not None:
        path = archive_dir / name
        if not verified(path, entry):
            raise ValueError(f"Missing archive or wrong SHA-256/size: {path}")
        return path

    cache.mkdir(parents=True, exist_ok=True)
    path = cache / name
    if verified(path, entry):
        return path

    print(f"Downloading {name}", flush=True)
    partial = None
    try:
        with NamedTemporaryFile(dir=cache, suffix=".part", delete=False) as stream:
            partial = Path(stream.name)
            with urlopen(f"{RELEASES}/{tag}/{name}", timeout=60) as response:
                shutil.copyfileobj(response, stream, length=1024 * 1024)
        if not verified(partial, entry):
            raise ValueError(f"Wrong SHA-256/size after downloading {name}")
        partial.replace(path)
    finally:
        if partial is not None:
            partial.unlink(missing_ok=True)
    return path


def destinations(archives):
    found = set()
    installs = []
    for name, archive in archives:
        files = 0
        for entry in archive.infolist():
            relative = entry.filename
            path = PurePosixPath(relative)
            if (
                not path.parts or relative != path.as_posix() or path.is_absolute()
                or any(part in (".", "..") for part in path.parts)
                or any(character in relative for character in ("\\", ":"))
                or stat.S_ISLNK(entry.external_attr >> 16)
            ):
                raise ValueError(f"Unsupported archive path: {relative}")
            group = managed_group(relative)
            if group is None and name == WINDOWS:
                # The player ZIP also carries application code.
                continue
            if group != name:
                raise ValueError(f"Unexpected path in {name}: {relative}")
            key = relative.casefold()
            if key in found:
                raise ValueError(f"Duplicate archive path: {relative}")
            found.add(key)
            installs.append((archive, entry, path))
            files += 1
        if not files:
            raise ValueError(f"No installable files in {name}")

    missing = REQUIRED.difference(path.as_posix() for _, _, path in installs)
    if missing:
        raise ValueError(f"Release is missing {', '.join(sorted(missing))}")
    return installs


def safe_target(root, relative):
    target = root
    for part in relative.parts:
        target = target / part
        try:
            info = target.lstat()
        except FileNotFoundError:
            continue
        if stat.S_ISLNK(info.st_mode) or (
            getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
        ):
            raise ValueError(f"Refusing to write through a link: {target}")
    return target


def install_file(archive, entry, target, preserve):
    if preserve and target.exists():
        return
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = None
    try:
        with NamedTemporaryFile(dir=target.parent, delete=False) as stream:
            partial = Path(stream.name)
            with archive.open(entry) as source:
                shutil.copyfileobj(source, stream, length=1024 * 1024)
        if preserve:
            with suppress(FileExistsError):
                if os.name == "nt":
                    partial.rename(target)
                else:
                    os.link(partial, target)
        else:
            partial.replace(target)
    finally:
        if partial is not None:
            partial.unlink(missing_ok=True)


def setup(root, archive_dir):
    tag, entries = read_manifest(root)
    cache = safe_target(root, PurePosixPath(".dist") / "downloads" / tag)
    paths = [fetch(entry, tag, archive_dir, cache) for entry in entries]
    with ExitStack() as stack:
        archives = [
            (entry["name"], stack.enter_context(ZipFile(path)))
            for entry, path in zip(entries, paths)
        ]
        installs = [
            (archive, entry, relative, safe_target(root, relative))
            for archive, entry, relative in destinations(archives)
        ]
        for archive, entry, relative, target in installs:
            install_file(archive, entry, target, preserve=relative.as_posix() == SEED_DATABASE)
    print(f"Installed assets for {tag}. Start the game with Choi_Ngay.bat on Windows.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive-dir", type=Path, help="use downloaded ZIP files from this directory")
    args = parser.parse_args()
    try:
        setup(ROOT, args.archive_dir)
    except (OSError, URLError, ValueError, KeyError, TypeError, BadZipFile) as exc:
        print(f"Setup failed: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
