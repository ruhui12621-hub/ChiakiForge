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

    def test_matching_lifecycle(self):
        import base64
        data = dict(obs_commit="abc", chiaki_commit="def")
        for obs, chi, expected in [(b"", b"", False), (b"StartChiakiController();", b"", False),
                                   (b"", b'"parent-pid"', False), (b"StartChiakiController();", b'"parent-pid"', True)]:
            for retries in (b"", b"QmlBackend::startObsConnection"):
                with patch.object(r, "api", side_effect=[dict(content=base64.b64encode(s)) for s in (obs, chi, retries)]):
                    self.assertEqual(r.supports_owner(data), expected and bool(retries))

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
        data = {name: dict(self.asset, name=name + ".zip") for name in ("chiaki", "source", "pad", "obs")}
        assets = list(data.values()) + [dict(self.asset, name=name) for name in (r.BUNDLE, "SHA256SUMS.txt")]
        published = {"body": "<!-- build:" + r.key(data) + " -->", "assets": assets}
        self.assertTrue(r.current(data, published))
        self.assertFalse(r.current(data, None))
        self.assertFalse(r.current(dict(data, pad_tag="v6.1.5"), published))
        for i in range(len(assets)):
            self.assertFalse(r.current(data, dict(published, assets=assets[:i] + assets[i+1:])))
        wrong = [dict(assets[0], digest="sha256:" + "a"*64)] + assets[1:]
        self.assertFalse(r.current(data, dict(published, assets=wrong)))

    def test_controller_source(self):
        commit = "a" * 40
        text = (f"Commit: https://github.com/{r.CHI}/tree/{commit}\n"
                f"Source archive: chiaki-ng-windows-source-{commit}-123-1.zip\n")
        self.assertEqual(r.controller_source(text)[2], commit)
        for old in (text.replace("-controller", ""), text.replace(commit, "b"*40, 1)):
            with self.assertRaises(ValueError):
                r.controller_source(old)

    def test_reject_full_only(self):
        releases = [dict(tag_name="v6.1.4", assets=[dict(self.asset, name="PadForge-v6.1.4-win-x64.zip")]),
                    dict(tag_name="latest"), dict(tag_name="obs", assets=[dict(self.asset, name="OBS-Studio-Windows-x64.zip")])]
        with patch.object(r, "api", side_effect=releases), patch.object(r, "tag_commit", return_value="a"*40):
            with self.assertRaises(ValueError):
                r.snapshot()

    def test_obs_release(self):
        obs = dict(self.asset, name="OBS-Studio-Windows-x64.zip")
        setup = dict(self.asset, name="OBS-Studio-Windows-x64-Setup.exe")
        with patch.object(r, "api", side_effect=[
            dict(tag_name="v6.1.4", assets=[dict(self.asset, name="PadForge-v6.1.4-win-x64.zip"),
                dict(self.asset, name="PadForge-v6.1.4-win-x64-lite.zip")]),
            dict(tag_name="latest", assets=[self.asset, dict(self.asset, name="chiaki-ng-Windows-Source.zip")]),
            dict(tag_name="33.0.3-ruhui.5", assets=[setup, obs]),
            *[{"object": {"type": "commit", "sha": c * 40}} for c in "abc"]
        ]) as api:
            data = r.snapshot()
        self.assertEqual(api.call_args_list[1].args[0], "ruhui12621-hub/chiaki-ng-controller")
        self.assertEqual(api.call_args_list[2].args[0], "ruhui12621-hub/obs-studio")
        self.assertEqual(data["pad"]["name"], "PadForge-v6.1.4-win-x64-lite.zip")
        self.assertEqual(data["obs"]["name"], obs["name"])
        self.assertNotEqual(r.key(data), r.key(dict(data, obs=dict(obs, id=99))))

        self.assertEqual(data["obs_commit"], "a" * 40)
        self.assertEqual(data["chiaki_commit"], "b" * 40)
        self.assertEqual(data["pad_commit"], "c" * 40)

    def test_release_must_match_compatibility_check(self):
        data = dict(launcher="a", chiaki_commit="b", obs_commit="c", pad_commit="d", obs=self.asset)
        r.require_tested(data, r.key(data))
        with self.assertRaises(ValueError):
            r.require_tested(data, None)
        for field in data:
            with self.assertRaises(ValueError):
                r.require_tested(dict(data, **{field:"changed"}), r.key(data))

    def test_annotated_tag(self):
        with patch.object(r, "api", side_effect=[
            {"object": {"type":"tag", "sha":"a"*40}},
            {"object": {"type":"commit", "sha":"b"*40}}
        ]):
            self.assertEqual(r.tag_commit(r.OBS, "test"), "b"*40)
