"""Relative paths assigned to the portable distribution archives."""

WINDOWS = "BangBang-Windows.zip"
LEGACY = "BangBang-Assets-Legacy.zip"
HTML5 = "BangBang-Assets-HTML5.zip"
ARCHIVE_NAMES = (WINDOWS, LEGACY, HTML5)
ASSET_TAG = "v1.0.0-portable"
SEED_DATABASE = "data/bangbang.sqlite3"


def managed_group(path: str) -> str | None:
    if path.startswith("www/rez/"):
        return LEGACY
    if path.startswith("www/assets/"):
        return HTML5
    if path.startswith("www/html5/"):
        relative = path.removeprefix("www/html5/")
        directory, separator, _ = relative.partition("/")
        if separator and (
            directory == "assets" or directory.startswith(("assets_m", "vendor_m"))
        ):
            return HTML5
        if not separator and relative.endswith(("_catalog.json", "_manifest.json")):
            return HTML5
    if path.startswith("runtime/python/") or path in (
        SEED_DATABASE,
        "data/fileList_unpacked.xml",
    ):
        return WINDOWS
    if path.startswith("data/xmlpack/") and path.endswith(".xml"):
        return WINDOWS
    return None
