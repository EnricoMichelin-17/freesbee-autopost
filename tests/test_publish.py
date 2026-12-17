"""Test della logica di coda e pubblicazione con un'API Instagram finta."""
import datetime as dt
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
import publish  # noqa: E402


class FakeAPI:
    def __init__(self, reject_ai_label=False, fail=False):
        self.calls, self.n = [], 0
        self.reject_ai_label, self.fail = reject_ai_label, fail

    def __call__(self, method, path, token, **params):
        self.calls.append((method, path, params))
        if self.fail:
            raise publish.PublishError("boom")
        if method == "POST" and path.endswith("/media"):
            if self.reject_ai_label and "is_ai_generated" in params:
                raise publish.PublishError("400 Invalid parameter is_ai_generated")
            self.n += 1
            return {"id": f"c{self.n}"}
        if path.endswith("/media_publish"):
            return {"id": "m1"}
        if params.get("fields") == "permalink":
            return {"permalink": "https://instagram.com/p/x"}
        return {"status_code": "FINISHED"}


class PublishTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        for name in ("QUEUE", "PUBLISHED", "FAILED"):
            p = self.tmp / name.lower()
            p.mkdir()
            setattr(publish, name, p)
        self.env = mock.patch.dict("os.environ", {"IG_ACCESS_TOKEN": "t", "IG_USER_ID": "42",
                                                  "GITHUB_REPOSITORY": "enrico/freesbee"})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.tmp)

    def add(self, name, kind, media, when="2000-01-01T00:00:00+01:00", **extra):
        folder = publish.QUEUE / name
        folder.mkdir()
        for m in media + ([extra["cover"]] if "cover" in extra else []):
            (folder / m).write_bytes(b"x")
        post = {"type": kind, "caption": "ciao #freesbee", "media": media,
                "publish_after": when, **extra}
        (folder / "post.json").write_text(json.dumps(post))
        return folder

    def run_main(self, fake):
        with mock.patch.object(publish, "api", fake), mock.patch.object(publish.time, "sleep"):
            return publish.main([])

    def test_carousel_published_and_moved(self):
        self.add("2026-12-10_0800_a", "carousel", ["01.jpg", "02.jpg", "03.jpg"])
        fake = FakeAPI()
        self.assertEqual(self.run_main(fake), 0)
        creates = [c for c in fake.calls if c[1] == "42/media"]
        self.assertEqual(len(creates), 4)  # 3 figli + carosello
        self.assertEqual(creates[-1][2]["children"], "c1,c2,c3")
        self.assertEqual(creates[-1][2]["is_ai_generated"], "true")
        self.assertTrue(creates[0][2]["image_url"].startswith(
            "https://raw.githubusercontent.com/enrico/freesbee/main/queue/2026-12-10_0800_a/"))
        done = publish.PUBLISHED / "2026-12-10_0800_a" / "published.json"
        self.assertEqual(json.loads(done.read_text())["media_id"], "m1")

    def test_reel_with_cover(self):
        self.add("2026-12-10_1300_r", "reel", ["video.mp4"], cover="cover.jpg")
        fake = FakeAPI()
        self.assertEqual(self.run_main(fake), 0)
        params = fake.calls[0][2]
        self.assertEqual(params["media_type"], "REELS")
        self.assertTrue(params["cover_url"].endswith("/cover.jpg"))

    def test_future_post_waits_and_order(self):
        self.add("2026-12-10_0800_a", "image", ["a.jpg"])
        self.add("2099-01-01_0800_z", "image", ["z.jpg"], when="2099-01-01T08:00:00+01:00")
        self.assertEqual(self.run_main(FakeAPI()), 0)
        self.assertEqual(self.run_main(FakeAPI()), 0)  # niente da fare
        self.assertTrue((publish.QUEUE / "2099-01-01_0800_z").exists())

    def test_ai_label_fallback(self):
        self.add("p", "image", ["a.jpg"])
        fake = FakeAPI(reject_ai_label=True)
        self.assertEqual(self.run_main(fake), 0)
        self.assertNotIn("is_ai_generated", fake.calls[1][2])

    def test_three_failures_go_to_failed(self):
        self.add("p", "image", ["a.jpg"])
        for _ in range(3):
            self.assertEqual(self.run_main(FakeAPI(fail=True)), 1)
        self.assertTrue((publish.FAILED / "p" / "attempts.json").exists())

    def test_publish_error_but_post_is_online(self):
        """Instagram risponde con errore a media_publish ma il post è uscito: niente doppioni."""
        self.add("p", "carousel", ["01.jpg", "02.jpg"])
        fake = FakeAPI()
        orig = fake.__call__

        def flaky(method, path, token, **params):
            if path.endswith("/media_publish"):
                fake.calls.append((method, path, params))
                raise publish.PublishError("403 Application request limit reached")
            if method == "GET" and path == "42/media":
                return {"data": [{"id": "m9", "caption": "ciao  #freesbee", "permalink": "u"}]}
            return orig(method, path, token, **params)

        self.assertEqual(self.run_main(flaky), 0)
        self.assertEqual(len([c for c in fake.calls if c[1].endswith("/media_publish")]), 1)
        info = json.loads((publish.PUBLISHED / "p" / "published.json").read_text())
        self.assertEqual(info["media_id"], "m9")

    def test_retry_skips_if_already_online(self):
        folder = self.add("p", "image", ["a.jpg"])
        (folder / "attempts.json").write_text(json.dumps([{"error": "x"}]))

        def online(method, path, token, **params):
            if method == "GET" and path == "42/media":
                return {"data": [{"id": "m5", "caption": "ciao #freesbee"}]}
            raise AssertionError(f"chiamata inattesa {method} {path}")

        self.assertEqual(self.run_main(online), 0)
        self.assertTrue((publish.PUBLISHED / "p" / "published.json").exists())

    def test_invalid_post_goes_to_failed(self):
        self.add("p", "carousel", ["solo-uno.jpg"])
        self.assertEqual(self.run_main(FakeAPI()), 1)
        self.assertTrue((publish.FAILED / "p" / "error.json").exists())


if __name__ == "__main__":
    unittest.main()
