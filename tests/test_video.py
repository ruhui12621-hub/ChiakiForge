"""Offline tests using synthetic pixels only."""
import base64
import json
from pathlib import Path
import struct
import sys
import unittest
from unittest.mock import patch
import zlib

if sys.platform == "win32":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "api"))
    import video
    import video_mcp


@unittest.skipUnless(sys.platform == "win32", "Windows video client")
class VideoTests(unittest.TestCase):
    def request(self, method, **params):
        return video_mcp.dispatch(dict(jsonrpc="2.0", id=1, method=method, params=params))

    def test_start_in_unicode_directory(self):
        import start
        from tempfile import TemporaryDirectory
        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "游戏 目录" / "ChiakiForge"
            plugin = root / "video-plugins/forge-frame/forge-frame.dll"
            plugin.parent.mkdir(parents=True)
            plugin.touch()
            with patch.object(start, "root", root), patch.object(start, "running", return_value=False), \
                 patch.object(start, "status", side_effect=[None, {"ok": True}]), \
                 patch.object(start.subprocess, "Popen") as popen, patch.object(start.time, "sleep"):
                popen.return_value.poll.return_value = None
                self.assertTrue(start.main()["ok"])
                args = popen.call_args.kwargs
                path = args["env"]["OBS_PLUGINS_PATH"]
                self.assertTrue(path.isascii())
                self.assertEqual((args["cwd"] / path).resolve(), plugin.parent.parent.resolve())

    def test_read_only_tools(self):
        tools = self.request("tools/list")["result"]["tools"]
        self.assertEqual({t["name"] for t in tools}, {"ps5_frame", "ps5_video_status"})
        self.assertTrue(all(t["annotations"]["readOnlyHint"] for t in tools))
        self.assertIn("error", self.request("tools/call", name="press"))
        self.assertIn("error", self.request("tools/call", name="ps5_frame", arguments={"step": True}))

    def test_png_crop_and_scale(self):
        # RGBA, four columns and two rows. Sample columns 1 and 3 on the second row.
        sample = (dict(width=4, height=2), bytes(range(32)))
        with patch.object(video, "capture", return_value=sample):
            result = self.request("tools/call", name="ps5_frame",
                                  arguments={"crop": [1, 1, 3, 1], "step": 2})
        meta, image = result["result"]["content"]
        self.assertEqual(json.loads(meta["text"])["image_width"], 2)
        png = base64.b64decode(image["data"], validate=True)
        self.assertEqual(png[:8], bytes.fromhex("89504e470d0a1a0a"))
        self.assertEqual(struct.unpack(">II", png[16:24]), (2, 1))
        self.assertEqual(zlib.decompress(png[41:-16]), bytes([0, 20, 21, 22, 28, 29, 30]))

    def test_offline_never_returns_an_image(self):
        with patch.object(video, "capture", side_effect=TimeoutError("No frame")):
            result = self.request("tools/call", name="ps5_frame")["result"]
        self.assertTrue(result["isError"])
        self.assertEqual([x["type"] for x in result["content"]], ["text"])
