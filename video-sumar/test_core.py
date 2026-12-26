"""Rulare: python -m unittest"""
import tempfile
import unittest
from pathlib import Path

import core


class CoreTest(unittest.TestCase):
    def test_check_url(self):
        for ok in ("https://youtu.be/x", "https://www.youtube.com/shorts/x", "https://www.instagram.com/reel/x/"):
            self.assertEqual(core.check_url(ok), ok)
        for bad in ("", None, "file:///etc/passwd", "https://youtube.com.evil.io/x", "https://notyoutube.com/x"):
            with self.assertRaises(core.AppError):
                core.check_url(bad)

    def test_pick_captions(self):
        def f(u):
            return [{"ext": "vtt", "url": "no"}, {"ext": "json3", "url": u}]
        auto = {"en": f("tradus"), "ro-orig": f("auto")}
        self.assertEqual(core.pick_captions({"language": "ro", "subtitles": {"ro": f("man")}, "automatic_captions": auto}), "man")
        self.assertEqual(core.pick_captions({"language": "ro", "subtitles": {"en": f("man-en")}, "automatic_captions": auto}), "auto")
        self.assertIsNone(core.pick_captions({"subtitles": {"live_chat": f("chat")}}))

    def test_transcript_format(self):
        data = {"events": [{"tStartMs": 0}, {"tStartMs": 1000, "segs": [{"utf8": "Bună"}, {"utf8": " ziua"}]},
                           {"tStartMs": 1500, "segs": [{"utf8": "\n"}]}, {"tStartMs": 3661000, "segs": [{"utf8": "Final"}]}]}
        self.assertEqual(core.format_transcript(core.parse_json3(data)), "[00:01] Bună ziua\n\n[1:01:01] Final")

    def test_save_sanitizes_name(self):
        with tempfile.TemporaryDirectory() as d:
            p = core.save(Path(d), "u", {"title": "../a/b: ț?", "id": "../x"}, "s", "t", "")
            self.assertEqual(p.parent, Path(d))


if __name__ == "__main__":
    unittest.main()
