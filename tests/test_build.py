import plistlib
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts import build


class BuildTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.ipa = self.root / "test.ipa"

    def fixture(self, bundle=build.BUNDLE, version="5.9.488", extra=None):
        with zipfile.ZipFile(self.ipa, "w") as z:
            z.writestr("Payload/Q.app/Info.plist", plistlib.dumps(dict(
                CFBundleIdentifier=bundle, CFBundleShortVersionString=version,
                CFBundleExecutable="Q")))
            z.writestr("Payload/Q.app/Q", b"fixture")
            if extra:
                z.writestr(extra, b"")

    def test_supported(self):
        self.fixture()
        self.assertEqual(build.check_ipa(self.ipa), "Q")

    def test_other_app(self):
        self.fixture(bundle="other")
        with self.assertRaises(ValueError):
            build.check_ipa(self.ipa)

    def test_other_version(self):
        self.fixture(version="6.0")
        with self.assertRaises(ValueError):
            build.check_ipa(self.ipa)

    def test_unsafe_path(self):
        self.fixture(extra="../outside")
        with self.assertRaises(ValueError):
            build.check_ipa(self.ipa)

    def test_multiple_apps(self):
        self.fixture(extra="Payload/B.app/Info.plist")
        with self.assertRaises(ValueError):
            build.check_ipa(self.ipa)

    def test_real_engine_in_nested_directory(self):
        build.BUILD.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=build.BUILD) as nested:
            work = Path(nested)
            engine = build.prepare(work)
            self.assertNotIn("ThreadPoolExecutor", (work / "engine/patch_app.py").read_text())
            keychain = (work / "engine/modules/core_keychain.c").read_text()
            self.assertIn("*result = format_keychain_item(attributes, k, v)", keychain)
            self.assertIn("ipa2mac_keychain.plist", keychain)
            self.assertIn("save_keychain_locked", keychain)
            self.fixture()
            app = engine.extract_ipa(self.ipa, str(self.root / "out"))
            self.assertEqual((Path(app) / "Q").read_bytes(), b"fixture")
