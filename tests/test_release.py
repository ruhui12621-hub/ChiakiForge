import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

from tools import release as r


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.asset = dict(state="uploaded", id=42, digest="sha256:" + "0"*64,
                          name="chiaki-ng-Windows-x64.zip", size=2,
                          browser_download_url="https://github.com/" + r.CHI + "/releases/download/latest/chiaki-ng-Windows-x64.zip")

    def test_reused_latest_tag(self):
        a = {"chiaki": self.asset, "chiaki_tag": "latest"}
        b = {**a, "chiaki": dict(self.asset, id=43)}
        self.assertEqual(r.key(a), r.key(dict(reversed(list(a.items())))))
        self.assertNotEqual(r.key(a), r.key(b))
        self.assertNotEqual(r.key(a), r.key({**a, "pad_tag": "v6.1.5"}))
        self.assertNotEqual(r.key(a), r.key({**a, "chiaki": dict(self.asset, digest="sha256:" + "1"*64)}))

    def test_missing_ambiguous_or_unfinished(self):
        for assets in [[], [self.asset]*2, [dict(self.asset, digest=None)], [dict(self.asset, state="new")]]:
            with self.assertRaises(ValueError):
                r.pick({"assets": assets}, r"chiaki-ng-Windows-x64\.zip")

    def test_wrong_hash(self):
        with patch.object(r, "OUT", self.root):
            (self.root / self.asset["name"]).write_bytes(b"XX")
            with self.assertRaises(ValueError):
                r.download(self.asset, r.CHI)

    def test_preserve_files(self):
        z = self.root / "input.zip"
        with ZipFile(z, "w") as f:
            f.writestr("nested/CHIAKI.exe", b"program")
            f.writestr("nested/plugins/core.dll", b"dependency")
        exe = r.unpack(z, self.root / "dest", "chiaki.exe")
        self.assertEqual(exe.read_bytes(), b"program")
        self.assertEqual((exe.parent / "plugins/core.dll").read_bytes(), b"dependency")

    def test_unsafe_and_duplicate_paths(self):
        for i, name in enumerate(["../outside", "/root", "A:stream", "con.txt", "a/../b", "CHIAKI.EXE", "copy/chiaki.exe"]):
            z = self.root / "input.zip"
            with ZipFile(z, "w") as f:
                f.writestr("chiaki.exe", b"ok")
                f.writestr(name, b"bad")
            with self.assertRaises(ValueError):
                r.unpack(z, self.root / str(i), "chiaki.exe")
        self.assertFalse((self.root / "outside").exists())

    def test_skip_only_a_complete_matching_release(self):
        data = {name: dict(self.asset, name=name + ".zip") for name in ("chiaki", "source", "pad")}
        assets = list(data.values()) + [dict(self.asset, name=name) for name in (r.BUNDLE, "SHA256SUMS.txt")]
        published = {"body": "<!-- build:" + r.key(data) + " -->", "assets": assets}
        self.assertTrue(r.current(data, published))
        self.assertFalse(r.current(data, None))
        self.assertFalse(r.current(dict(data, pad_tag="v6.1.5"), published))
        for i in range(len(assets)):
            self.assertFalse(r.current(data, dict(published, assets=assets[:i] + assets[i+1:])))
        wrong = [dict(assets[0], digest="sha256:" + "a"*64)] + assets[1:]
        self.assertFalse(r.current(data, dict(published, assets=wrong)))
