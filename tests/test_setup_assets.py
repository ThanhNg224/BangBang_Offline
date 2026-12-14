from contextlib import redirect_stdout
from hashlib import sha256
from io import StringIO
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from release_layout import ARCHIVE_NAMES, ASSET_TAG, HTML5, LEGACY, SEED_DATABASE, WINDOWS
from setup_assets import setup


class ReleaseSetupTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name) / "checkout"
        self.root.mkdir()
        self.packs = Path(temp.name) / "packs"
        self.packs.mkdir()
        self.contents = {
            WINDOWS: {
                "server/app.py": b"release code",
                "runtime/python/python.exe": b"windows runtime",
                "data/fileList_unpacked.xml": b"<assets/>",
                SEED_DATABASE: b"seed database",
            },
            LEGACY: {"www/rez/zh_CN/asset.png": b"legacy"},
            HTML5: {
                "www/html5/assets_m6/asset.png": b"html5",
                "www/html5/m6_asset_catalog.json": b"{}",
            },
        }

    def write_packs(self):
        entries = []
        for name in ARCHIVE_NAMES:
            pack = self.packs / name
            with ZipFile(pack, "w") as archive:
                for path, contents in self.contents[name].items():
                    archive.writestr(path, contents)
            data = pack.read_bytes()
            entries.append({"name": name, "size": len(data), "sha256": sha256(data).hexdigest()})
        manifest = {"tag": ASSET_TAG, "archives": entries}
        (self.root / "release-assets.json").write_text(json.dumps(manifest), encoding="utf-8")

    def run_setup(self):
        with redirect_stdout(StringIO()):
            setup(self.root, self.packs)

    def test_install_and_rerun_preserve_live_database_and_source(self):
        self.write_packs()
        source = self.root / "server/app.py"
        source.parent.mkdir()
        source.write_bytes(b"local edits")

        self.run_setup()
        seed = self.root / SEED_DATABASE
        self.assertEqual(seed.read_bytes(), b"seed database")
        seed.write_bytes(b"player progress")

        self.run_setup()
        self.assertEqual(source.read_bytes(), b"local edits")
        self.assertEqual(seed.read_bytes(), b"player progress")
        for group in (LEGACY, HTML5):
            for path, content in self.contents[group].items():
                self.assertEqual((self.root / path).read_bytes(), content)

    def test_corrupt_archive_does_not_install_other_archives(self):
        self.write_packs()
        path = self.packs / HTML5
        data = bytearray(path.read_bytes())
        data[0] ^= 1
        path.write_bytes(data)
        with self.assertRaisesRegex(ValueError, "wrong SHA-256"):
            self.run_setup()
        self.assertFalse((self.root / SEED_DATABASE).exists())

    def test_wrong_asset_path_is_rejected_before_install(self):
        self.contents[HTML5]["server/app.py"] = b"wrong archive"
        self.write_packs()
        with self.assertRaisesRegex(ValueError, "Unexpected path"):
            self.run_setup()
        self.assertFalse((self.root / SEED_DATABASE).exists())

    @unittest.skipIf(sys.platform == "win32", "Windows may require permission to create a symlink")
    def test_refuses_to_install_through_symlink(self):
        self.write_packs()
        elsewhere = self.packs / "redirected"
        elsewhere.mkdir()
        (self.root / "www").symlink_to(elsewhere, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, "Refusing to write through a link"):
            self.run_setup()
        self.assertFalse(list(elsewhere.iterdir()))
        self.assertFalse((self.root / SEED_DATABASE).exists())


if __name__ == "__main__":
    unittest.main()
