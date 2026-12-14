from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import package_release
from release_layout import ARCHIVE_NAMES, HTML5, LEGACY, WINDOWS


class PackageReleaseTest(unittest.TestCase):
    def test_publish_into_existing_empty_output_with_windows_rename_rules(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            payload = root / "payload"
            payload.write_bytes(b"release data")
            output = root / "output"
            output.mkdir()
            assets = {
                WINDOWS: {"data/bangbang.sqlite3": payload},
                LEGACY: {"www/rez/a.png": payload},
                HTML5: {"www/html5/assets/a.png": payload},
            }
            def require_new_destination(operation):
                def invoke(staging, destination):
                    if destination.exists():
                        raise FileExistsError(destination)
                    return operation(staging, destination)
                return invoke

            with (
                patch.object(package_release, "asset_files", return_value=assets),
                patch.object(package_release, "tracked_code", return_value=[]),
                patch.object(Path, "rename", require_new_destination(Path.rename)),
                patch.object(Path, "replace", require_new_destination(Path.replace)),
            ):
                package_release.package(root, output)

            self.assertEqual(
                {path.name for path in output.iterdir()},
                {*ARCHIVE_NAMES, "release-assets.json", "SHA256SUMS.txt"},
            )


if __name__ == "__main__":
    unittest.main()
